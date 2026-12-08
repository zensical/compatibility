# Copyright (c) 2026 Zensical and contributors

# SPDX-License-Identifier: MIT
# All contributions are certified under the DCO

# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to
# deal in the Software without restriction, including without limitation the
# rights to use, copy, modify, merge, publish, distribute, sublicense, and/or
# sell copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:

# The above copyright notice and this permission notice shall be included in
# all copies or substantial portions of the Software.

# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NON-INFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
# FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS
# IN THE SOFTWARE.

"""Build copied projects through public CLIs and retain comparison evidence."""

from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import time
from pathlib import Path, PurePosixPath, PureWindowsPath

import yaml

from compatibility import (
    blog,
    git_authors,
    macros,
    media,
    meta_descriptions,
    notebooks,
    optimize,
    privacy,
    rendering,
    search,
    social,
    tags,
)
from compatibility.checks import CHECKS
from compatibility.publication import publication, references, tag_content
from scripts.prepare_fonts import prepare_fonts

EXTRACTORS = {
    **CHECKS,
    "blog": blog.extract,
    "git-authors": git_authors.extract,
    "media": media.extract,
    "notebooks": notebooks.extract,
    "social": social.extract,
    "search": search.extract,
    "search-config": search.configuration,
    "tags": tags.extract,
    "publication": publication,
    "references": references,
    "tag-content": tag_content,
    "macros-diagnostics": macros.diagnostics,
    "content": rendering.content,
    "lightbox": rendering.lightbox,
    "llmstxt": rendering.llmstxt,
    "meta-descriptions": meta_descriptions.extract,
    "offline": rendering.offline,
    "privacy": privacy.extract,
    "optimize": optimize.extract,
}


def check_names(spec: dict) -> list[str]:
    names = spec["check"]
    return [names] if isinstance(names, str) else names


def observe(site: Path, spec: dict) -> dict:
    names = check_names(spec)
    values = {name: EXTRACTORS[name](site) for name in names}
    return values[names[0]] if isinstance(spec["check"], str) else values


def render(value: object) -> str:
    return json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def write_json(path: Path, value: object) -> None:
    path.write_text(render(value), encoding="utf-8")


def pointer(value: object, path: str) -> object:
    # RFC 6901 preserves empty keys, including the homepage search location.
    for part in path[1:].split("/") if path else []:
        key = part.replace("~1", "/").replace("~0", "~")
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def replace(value: dict, path: str, expected: object) -> None:
    parent, _, key = path.rpartition("/")
    target = pointer(value, parent)
    key = key.replace("~1", "/").replace("~0", "~")
    target[int(key) if isinstance(target, list) else key] = expected


def compare(left: dict, right: dict, differences: list[dict]) -> str:
    """Accept only exact, documented pairs at individual JSON pointers."""
    left = json.loads(render(left))
    right = json.loads(render(right))
    for rule in differences:
        assert rule["reason"].strip(), "expected difference needs a reason"
        if "member" in rule:
            first = pointer(left, rule["path"])
            second = pointer(right, rule["path"])
            assert isinstance(first, list) and isinstance(second, list)
            value = rule["member"]
            counts = (rule["mkdocs"], rule["zensical"])
            assert (
                counts[0] != counts[1]
                and (first.count(value), second.count(value)) == counts
            ), f"expected member counts changed at {rule['path']}"
            values = first if counts[0] > counts[1] else second
            for _ in range(abs(counts[0] - counts[1])):
                values.remove(value)
            continue
        membership = [
            engine for engine in ("mkdocs", "zensical") if f"{engine}_only" in rule
        ]
        if membership:
            assert len(membership) == 1, "membership difference needs one engine"
            engine = membership[0]
            expected = rule[f"{engine}_only"]
            selected, other = (left, right) if engine == "mkdocs" else (right, left)
            values = pointer(selected, rule["path"])
            opposite = pointer(other, rule["path"])
            assert isinstance(values, list) and isinstance(opposite, list), (
                "membership differences require lists"
            )
            assert values.count(expected) == 1 and expected not in opposite, (
                f"expected membership difference changed at {rule['path']}: {expected!r}"
            )
            values.remove(expected)
            continue
        missing = object()
        actual = []
        expected = []
        for engine, manifest in (("mkdocs", left), ("zensical", right)):
            absent = rule.get(f"{engine}_missing", False)
            try:
                value = pointer(manifest, rule["path"])
            except KeyError:
                if not absent:
                    raise
                value = missing
            actual.append(value)
            expected.append(missing if absent else rule[engine])
        assert expected[0] != expected[1], "difference must describe unequal values"
        assert actual == expected, (
            f"expected difference changed at {rule['path']}: {actual!r}; "
            f"expected {expected!r}. {rule['reason']}"
        )
        if expected[0] is missing:
            parent, _, key = rule["path"].rpartition("/")
            del pointer(right, parent)[key.replace("~1", "/").replace("~0", "~")]
        else:
            replace(right, rule["path"], rule["mkdocs"])
    return "".join(
        difflib.unified_diff(
            render(left).splitlines(keepends=True),
            render(right).splitlines(keepends=True),
            fromfile="mkdocs.json",
            tofile="zensical.json",
        )
    )


def environment(python: Path, module: str) -> dict:
    """Record installed distributions and the actual native extension bytes."""
    command = """
import hashlib, importlib.metadata as md, importlib.util, json, platform, subprocess, sys
from pathlib import Path
module = sys.argv[1]
spec = importlib.util.find_spec(module)
info = {'python': sys.executable, 'prefix': sys.prefix,
        'python_version': sys.version, 'platform': platform.platform(),
        'module': spec.origin if spec else None,
        'packages': {d.metadata['Name']: d.version for d in md.distributions()},
        'direct_sources': {d.metadata['Name']: json.loads(value)
                           for d in md.distributions()
                           if (value := d.read_text('direct_url.json'))}}
receipt = Path(sys.prefix).parent / 'oracle-source.json'
if module == 'mkdocs' and receipt.is_file():
    info['oracle_source'] = json.loads(receipt.read_text())
patch_receipt = Path(sys.prefix) / 'compatibility-material-patch.json'
if module == 'mkdocs' and patch_receipt.is_file():
    patch = json.loads(patch_receipt.read_text())
    assert hashlib.sha256(Path(patch['path']).read_bytes()).hexdigest() == patch['patched_sha256'], 'Material social patch receipt does not match installed source; rerun scripts/patch_material.py'
    if 'optimize' in patch:
        optimize = patch['optimize']
        assert hashlib.sha256(Path(optimize['path']).read_bytes()).hexdigest() == optimize['patched_sha256'], 'Material optimize patch receipt does not match installed source; rerun scripts/patch_material.py'
    if 'privacy' in patch:
        privacy = patch['privacy']
        assert hashlib.sha256(Path(privacy['path']).read_bytes()).hexdigest() == privacy['patched_sha256'], 'Material privacy patch receipt does not match installed source; rerun scripts/patch_material.py'
    info['oracle_patches'] = [patch]
candidate_receipt = Path(sys.prefix) / 'compatibility-candidate.json'
if module == 'zensical' and candidate_receipt.is_file():
    info['candidate_source'] = json.loads(candidate_receipt.read_text())
if module == 'zensical' and spec and spec.submodule_search_locations:
    info['native_extensions'] = {
        str(p): hashlib.sha256(p.read_bytes()).hexdigest()
        for root in spec.submodule_search_locations for p in Path(root).glob('*')
        if p.suffix in {'.so', '.pyd'}
    }
    parents = () if Path(spec.origin).is_relative_to(Path(sys.prefix)) else Path(spec.origin).parents
    for parent in parents:
        if (parent / '.git').exists():
            info['checkout'] = {
                'path': str(parent),
                'commit': subprocess.check_output(['git', '-C', str(parent),
                           'rev-parse', 'HEAD'], text=True).strip(),
                'status': subprocess.check_output(['git', '-C', str(parent),
                           'status', '--porcelain'], text=True),
            }
            break
print(json.dumps(info))
"""
    result = subprocess.run(
        [str(python), "-c", command, module],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
        env=process_environment(),
    )
    info = json.loads(result.stdout)
    assert info["module"], f"{module} is not installed in {python}"
    return info


def process_environment() -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    for name in ("PYTHONPATH", "PYTHONHOME", "MIKE_DOCS_VERSION"):
        env.pop(name, None)
    env.update(PYTHONNOUSERSITE="1", NO_COLOR="1", TZ="UTC")
    return env


def discover(root: Path, combinations: bool = False) -> list[Path]:
    groups = [root / "plugins"]
    if combinations:
        groups.append(root / "combinations")
    return sorted(path.parent for group in groups for path in group.rglob("case.json"))


def validate_case(case: Path, root: Path) -> dict:
    spec = json.loads((case / "case.json").read_text(encoding="utf-8"))
    assert spec.get("assertions") or spec.get("failure"), (
        "case needs an output contract"
    )
    failures = spec.get("failure", {})
    variables = spec.get("environment", {})
    assert isinstance(variables, dict) and set(variables) <= {"MIKE_DOCS_VERSION"}, "only MIKE_DOCS_VERSION may be set by a case"
    assert all(isinstance(value, str) for value in variables.values()), "case environment values must be strings"
    assert set(failures) <= {"mkdocs", "zensical"}, "unknown failure engine"
    if len(failures) == 1:
        assert spec.get("assertions") and spec.get("reason", "").strip(), (
            "an asymmetric rejection needs a successful output contract and reason"
        )
    for step in [{}, *spec.get("steps", [])]:
        gap = step.get("known_gap", spec.get("known_gap"))
        if gap is not None:
            assert gap.strip(), "known output gap needs a reason"
            assert not failures, "output gaps require successful builds"
            assert step.get("differences", spec.get("differences")), (
                "known output gaps require exact differences at every checkpoint"
            )
    names = check_names(spec)
    assert isinstance(names, list) and names and len(names) == len(set(names)), (
        "checks must be a nonempty unique list"
    )
    assert set(names) <= EXTRACTORS.keys(), f"unknown check in {case}"
    config = yaml.load(
        (case / "project" / "mkdocs.yml").read_text("utf-8"), Loader=yaml.BaseLoader
    )
    # Plugins are explicit: MkDocs must not add its default search plugin.
    assert isinstance(config.get("plugins"), list), "declare plugins explicitly"
    plugins = [next(iter(p)) if isinstance(p, dict) else p for p in config["plugins"]]
    subjects = set(plugins)
    if spec["plugins"] != ["search"]:
        subjects.discard("search")
    assert subjects == set(spec["plugins"]), f"plugin declaration mismatch: {case}"
    if case.relative_to(root).parts[0] == "plugins":
        assert len(subjects) == 1, f"isolated case enables several plugins: {case}"
    assert config.get("docs_dir", "docs") == "docs", "fixture docs_dir must be docs"
    assert config.get("site_dir", "site") == "site", "fixture site_dir must be site"
    for name in (".cache", "site"):
        assert not (case / "project" / name).exists(), (
            f"generated fixture input: {name}"
        )
    validate_history(spec.get("git", []))
    for step in spec.get("steps", []):
        if "commit" in step:
            assert spec.get("git"), "commit steps require a Git history"
            validate_history([step["commit"]])
    privacy.validate(case, spec)
    return spec


def check_build(outcome: dict, engine: str, phase: Path, failures: dict) -> None:
    path = phase / f"{engine}.log"
    log = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
    log = re.sub(r"\x1b\[[0-9;]*m", "", log)
    tail = "\n".join(log.splitlines()[-80:])
    diagnostic = f"see {phase}\n{tail}"
    assert not outcome["timed_out"], f"{engine} timed out; {diagnostic}"
    if engine in failures:
        assert outcome["exit_code"] > 0, f"{engine} did not reject; {diagnostic}"
        assert re.search(failures[engine], log, re.IGNORECASE), (
            f"{engine} rejected for the wrong reason; {diagnostic}"
        )
    else:
        assert outcome["exit_code"] == 0, (
            f"{engine} build failed (exit {outcome['exit_code']}); {diagnostic}"
        )


def stop_process(process: subprocess.Popen, *, interrupt: bool = False) -> None:
    """Stop a builder and its descendants, allowing servers to close first."""
    if process.poll() is not None:
        return
    if interrupt:
        try:
            process.send_signal(
                signal.CTRL_BREAK_EVENT if os.name == "nt" else signal.SIGINT
            )
            process.wait(timeout=5)
            return
        except (OSError, subprocess.TimeoutExpired):
            pass
    if process.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/PID", str(process.pid), "/T", "/F"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=10,
            check=False,
        )
    else:
        os.killpg(process.pid, signal.SIGKILL)
    process.wait(timeout=5)


def build(
    python: Path,
    engine: str,
    project: Path,
    phase: Path,
    *,
    clean: bool,
    strict: bool,
    timeout: int,
    environment: dict[str, str] | None = None,
) -> dict:
    command = [str(python), "-m", engine, "build", "--config-file", str(project / "mkdocs.yml")]
    if clean:
        command.append("--clean")
    if strict:
        command.append("--strict")
    started = time.monotonic()
    with (phase / f"{engine}.log").open("w", encoding="utf-8") as log:
        with subprocess.Popen(
            command,
            cwd=project,
            stdout=log,
            stderr=log,
            env=process_environment() | (environment or {}),
            start_new_session=os.name == "posix",
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0,
        ) as process:
            try:
                code = process.wait(timeout=timeout)
                timed_out = False
            except subprocess.TimeoutExpired:
                stop_process(process)
                code, timed_out = None, True
        log.write(f"\nexit: {code}; timeout: {timed_out}\n")
    outcome = {
        "command": command,
        "cwd": str(project),
        "environment": environment or {},
        "exit_code": code,
        "timed_out": timed_out,
        "seconds": round(time.monotonic() - started, 3),
    }
    write_json(phase / f"{engine}-build.json", outcome)
    return outcome


def mutate(project: Path, step: dict) -> None:
    def local(name: str) -> Path:
        result = project / name
        assert result.resolve().is_relative_to(project.resolve()), (
            "mutation escapes project"
        )
        return result

    for source, destination in step.get("copy", {}).items():
        target = local(destination)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(local(source), target)
    for name in step.get("remove", []):
        local(name).unlink()
    if "path" not in step:
        return
    path = local(step["path"])
    if step.get("delete"):
        path.unlink()
    else:
        before = path.read_text(encoding="utf-8")
        assert before.count(step["before"]) == 1, "mutation must match once"
        # LF source lines are preserved so Git blame counts are stable on Windows.
        path.write_text(before.replace(step["before"], step["after"]), encoding="utf-8", newline="\n")


def validate_history(commits: list[dict]) -> None:
    """Validate deterministic commit identities and project-relative paths."""
    assert isinstance(commits, list), "git must be a list of commits"
    for commit in commits:
        assert set(commit) <= {"author", "email", "date", "message", "paths", "mutations", "revision_file"}, "unknown Git fixture option"
        for name in ("author", "email", "date", "message"):
            assert isinstance(commit.get(name), str) and commit[name].strip(), f"Git commits require {name}"
        paths = commit.get("paths")
        assert isinstance(paths, list) and paths, "Git commits require explicit paths"
        for name in [*paths, *([commit["revision_file"]] if "revision_file" in commit else [])]:
            # Both path syntaxes are checked so fixture validation is independent of the host OS.
            for path in (PurePosixPath(name), PureWindowsPath(name)):
                assert name and not path.anchor and path.parts and ".git" not in path.parts and ".." not in path.parts, "Git path escapes project"
        assert isinstance(commit.get("mutations", []), list), "Git mutations must be a list"


def git_command(project: Path, *args: str, identity: dict | None = None) -> str:
    """Run Git without inherited repository state, hooks, signing, or identity."""
    env = {name: value for name, value in process_environment().items() if not name.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, LC_ALL="C")
    if identity is not None:
        env.update(
            GIT_AUTHOR_NAME=identity["author"], GIT_AUTHOR_EMAIL=identity["email"],
            GIT_COMMITTER_NAME=identity["author"], GIT_COMMITTER_EMAIL=identity["email"],
            GIT_AUTHOR_DATE=identity["date"], GIT_COMMITTER_DATE=identity["date"],
        )
    result = subprocess.run(
        ["git", "-c", "core.hooksPath=" + os.devnull, "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", "-C", str(project), *args],
        env=env, capture_output=True, text=True, encoding="utf-8", timeout=30, check=False,
    )
    assert result.returncode == 0, f"Git fixture failed: {args}\n{result.stdout}{result.stderr}"
    return result.stdout.rstrip("\n")


def commit_history(project: Path, commit: dict) -> None:
    """Apply fixture mutations and record one commit with a fixed identity."""
    for change in commit.get("mutations", []):
        mutate(project, change)
    for name in commit["paths"]:
        assert (project / name).resolve().is_relative_to(project.resolve()), "Git path escapes project"
    git_command(project, "add", "--", *commit["paths"])
    git_command(project, "commit", "-qm", commit["message"], identity=commit)
    if "revision_file" in commit:
        path = project / commit["revision_file"]
        assert path.resolve().is_relative_to(project.resolve()), "Git revision file escapes project"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(git_command(project, "rev-parse", "HEAD") + "\n", encoding="utf-8", newline="\n")


def prepare_history(project: Path, commits: list[dict]) -> None:
    """Create an independent repository for one copied builder project."""
    validate_history(commits)
    git_command(project, "init", "-q", "--initial-branch=main", "--template=")
    for commit in commits:
        commit_history(project, commit)


def run_case(
    case: Path, spec: dict, interpreters: dict[str, Path], output: Path
) -> None:
    with privacy.fixture(case, spec) as remote:
        _run_case(case, spec, interpreters, output, remote)


def _run_case(
    case: Path, spec: dict, interpreters: dict[str, Path], output: Path,
    remote: privacy.Fixture | None,
) -> None:
    projects = {}
    for engine in interpreters:
        project = output / engine
        shutil.copytree(case / "project", project)
        projects[engine] = project
        if spec.get("git"):
            prepare_history(project, spec["git"])
        if remote is not None:
            remote.prepare(project)
    sources = {
        p.relative_to(case / "project").as_posix(): hashlib.sha256(
            p.read_bytes()
        ).hexdigest()
        for p in sorted((case / "project").rglob("*"))
        if p.is_file()
    }
    write_json(output / "inputs.json", sources)
    write_json(output / "case.json", spec)
    for seed in spec.get("seed", []):
        if seed["source"] == ".cache/fonts":
            prepare_fonts()
        source = Path(__file__).resolve().parents[1] / seed["source"]
        assert source.resolve().is_relative_to(Path(__file__).resolve().parents[1]), (
            "seed escapes repository"
        )
        hashes = {
            p.relative_to(source).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(source.rglob("*"))
            if p.is_file()
        }
        write_json(output / "seed-inputs.json", hashes)
        for project in projects.values():
            destination = project / seed["destination"]
            assert destination.resolve().is_relative_to(project.resolve()), (
                "seed escapes project"
            )
            shutil.copytree(source, destination)
    steps = [{"name": "cold", "clean": True}]
    if spec.get("warm"):
        steps.append({"name": "warm", "clean": False})
    steps.extend(spec.get("steps", []))
    previous = {}
    snapshots = {}
    for index, step in enumerate(steps):
        phase = output / f"{index:02}-{step['name']}"
        phase.mkdir()
        if any(key in step for key in ("path", "copy", "remove")):
            for project in projects.values():
                mutate(project, step)
        if "commit" in step:
            for project in projects.values():
                commit_history(project, step["commit"])
        outcomes = {}
        for engine, python in interpreters.items():
            before = remote.snapshot() if remote is not None else None
            environment = spec.get("environment", {}) | (remote.environment() if remote is not None else {})
            if "git" in spec:
                # Fixture discovery is stopped before the suite's own repository.
                environment.update(GIT_CEILING_DIRECTORIES=str(projects[engine].parent), GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
            outcomes[engine] = build(
                python,
                engine,
                projects[engine],
                phase,
                clean=step.get("clean", False),
                strict=spec.get("strict", True),
                timeout=spec.get("timeout", 120),
                environment=environment,
            )
            if remote is not None:
                remote.record(before, phase, engine, step["name"], successful=outcomes[engine]["exit_code"] == 0)
        for engine, outcome in outcomes.items():
            check_build(outcome, engine, phase, spec.get("failure", {}))
        if set(spec.get("failure", {})) == set(interpreters):
            continue
        manifests = {}
        for engine, project in projects.items():
            if engine in spec.get("failure", {}):
                continue
            assert (project / "site" / "index.html").is_file(), (
                f"{engine} homepage missing"
            )
            manifest = observe(project / "site", spec)
            if remote is not None:
                manifest = remote.normalize(manifest)
            assert manifest, f"empty manifest: {engine}"
            write_json(phase / f"{engine}.json", manifest)
            manifests[engine] = manifest
        # Write the unmodified diff even when an expected difference is accepted.
        raw_diff = (
            compare(manifests["mkdocs"], manifests["zensical"], [])
            if len(manifests) == 2
            else ""
        )
        (phase / "raw.diff").write_text(raw_diff, encoding="utf-8")
        for engine, manifest in manifests.items():
            for assertion in step.get("assertions", spec.get("assertions", [])):
                if assertion.get("engine", engine) != engine:
                    continue
                value = pointer(manifest, assertion["path"])
                assert (
                    len(value) == assertion["count"]
                    if "count" in assertion
                    else value == assertion["value"]
                ), (
                    f"{engine} contract failed at {assertion['path']}; see {phase}\n"
                    f"Expected: {render(assertion)}\nObserved: {render(value)}"
                )
            changed = step.get("changed")
            if isinstance(changed, dict):
                assert (manifest != previous[engine]) == changed[engine], (
                    f"{engine} output change contract failed"
                )
            elif changed:
                assert manifest != previous[engine], f"{engine} output did not change"
            if step["name"] == "warm":
                assert manifest == previous[engine], (
                    f"{engine} changed on unchanged build"
                )
        if len(manifests) != 2:
            write_json(
                phase
                / (
                    "known-gap.json"
                    if "zensical" in spec["failure"]
                    else "accepted-difference.json"
                ),
                {"failure": spec["failure"], "reason": spec["reason"]},
            )
            previous = manifests
            continue
        difference = compare(
            manifests["mkdocs"],
            manifests["zensical"],
            step.get("differences", spec.get("differences", [])),
        )
        (phase / "unexpected.diff").write_text(difference, encoding="utf-8")
        assert not difference, (
            f"compatibility regression; see {phase / 'unexpected.diff'}\n{difference}"
        )
        gap = step.get("known_gap", spec.get("known_gap"))
        if gap is not None:
            assert raw_diff, "known output gap resolved; review its declaration"
            write_json(phase / "known-gap.json", {"reason": gap})
        if "social" in check_names(spec):
            social_manifests = (
                manifests
                if isinstance(spec["check"], str)
                else {
                    engine: manifest["social"] for engine, manifest in manifests.items()
                }
            )
            visuals = social.compare_cards(
                projects["mkdocs"] / "site",
                projects["zensical"] / "site",
                social_manifests["mkdocs"]["cards"],
                spec.get("pixel_budgets", {}),
                step.get("pixel_differences", spec.get("pixel_differences", [])),
            )
            write_json(phase / "pixels.json", visuals)
            current = {
                engine: social.snapshot(project / "site", social_manifests[engine])
                for engine, project in projects.items()
            }
            write_json(phase / "snapshots.json", current)
            for engine, kinds in step.get("changes", {}).items():
                for kind, changed in kinds.items():
                    assert (
                        current[engine][kind] != snapshots[engine][kind]
                    ) == changed, (
                        f"{engine} {kind} lifecycle contract failed; see {phase}"
                    )
            if step["name"] == "warm":
                assert current == snapshots, "card pixels changed on unchanged build"
            assert all(value["accepted"] for value in visuals.values()), (
                f"card pixels differ; see {phase / 'pixels.json'}\n{render(visuals)}"
            )
            snapshots = current
        previous = manifests
