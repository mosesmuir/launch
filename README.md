# Launch

Review a static site release from a terminal. Publish exactly the merge you
reviewed, then roll back without rewriting Git history.

I built Launch to publish from my phone. An agent could draft a page and
open a pull request. I wanted the last decision to stay with me.
[Lab 000](https://mosesmuir.com/labs/#lab-000-notes) tells the story.

## Try it offline

On Linux with Python 3.9+ at /usr/bin/python3, Git 2.28+ at /usr/bin/git,
Bash and GNU coreutils, run these from the clone.

```sh
./launch --help
./demo
./demo --test
```

The demo builds a temporary Git repository, rehearses a release, publishes
two versions, restores the first and verifies its bytes. It removes the
temporary repository on exit. The tests print expected STOP messages.
Look for PASS at the end. No account, network or web server required.

## Example · publish a page and a directory

From the Launch clone, run this in a Bash subshell. It creates a temporary
Git repository and removes it on exit. No remote or credentials are needed.

```bash
(
  set -eu
  unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_COMMON_DIR
  export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
  tool="$PWD/launch"
  work=$(mktemp -d)
  trap 'rm -rf -- "$work"' EXIT
  cd "$work"
  git init -q -b main
  git config user.name Demo
  git config user.email demo@example.org
  git commit -qm "Start" --allow-empty
  git switch -qc pages
  mkdir -p public/docs
  echo "Home" > public/index.html
  echo "Guide" > public/docs/guide.html
  echo "Draft" > public/draft.html
  git add public
  git commit -qm "Add pages"
  "$tool" manifest --source public > SHA256SUMS
  git add SHA256SUMS
  git commit -qm "Record checksums"
  head=$(git rev-parse HEAD)
  git switch -q main
  git merge -q --no-ff -m "Merge pages" pages

  "$tool" init --source public --yes index.html docs
  "$tool" scan
  "$tool" -n --expect "$head"
  "$tool" -c --expect "$head"
  "$tool" -y
  "$tool" -v
  test -f .git/launch/current/docs/guide.html
  test ! -e .git/launch/current/draft.html
)
```

Look for `Unapproved draft.html` and `2 local files verified`. The draft
is in the Git commit and the checksum manifest, but outside the release.
The example applies its own plan immediately in a disposable repository.
For real changes, review the plan before invoking `-y`.

## Command reference

Run `launch --help` or `launch init --help` for help in the terminal.

| Command or option | Effect |
| --- | --- |
| `launch` | Review and confirm a local switch. Enter cancels. |
| `init [--source DIR] [PATH ...]` | Choose the initial files from local main. Default directory is `site`. |
| `add [PATH ...]` / `remove [PATH ...]` | Edit the local list. Directories expand once. |
| `init`, `add`, `remove` with `-y` / `--yes` | Save explicit paths without prompting. No release. |
| `config` / `scan` | Show the selection or compare it with local main. |
| `manifest [--source DIR]` | Write checksums for the full source at HEAD to standard output. |
| `-n`, `--dry-run` | Rehearse without changing the live pointer. |
| `-c`, `--codes` | Save a single-use release plan for five minutes. |
| `-y`, `--yes` | Apply a matching release plan. This changes the live pointer. |
| `--expect SHA` | Require the reviewed 40-character second-parent ID for a forward release. |
| `-r`, `--rollback` | Restore previous content. Can be paired with one of `-n`, `-c` or `-y`. |
| `-v`, `--verify` | Check the current local release against Git. Run alone. |
| `-moo`, `--moo` | Preview the rocket and cow. Run alone. |
| `-h`, `--help` / `--version` | Print help or the version and exit. |

## Pick a source and its allowed files

Run Launch from the root of a trusted SHA-1 Git clone. Keep the executable
outside the content repository and on your PATH. It never fetches. Setup
reads the committed tree on **local main**, including nested directories.
Uncommitted edits and untracked files are invisible.

For guided setup run `launch init`. Enter a source directory such as
`public`, then type `index.html docs assets` to select a file and two
directories. Check the expanded list. Pressing Enter at confirmation cancels.

For scripts, choose **one** starting point. These commands
save a local selection without prompts. Neither publishes anything.

```sh
launch init --source public --yes index.html docs assets
# Or select every file currently under public/
launch init --source public --yes .
```

Paths are relative to the source directory. The default source is `site`.
Directory selections expand once. If someone adds `docs/new.html`, it
stays out until explicitly approved. Use these commands from the same clone.

```sh
launch config
launch scan
launch add --yes docs/new.html
launch remove --yes assets
```

Omit `--yes` for review. Changes invalidate the five-minute release plan.
Removing a path affects the next release. It does not erase the live file
or older snapshots. Rollback stops if it would restore a revoked path.
At least one file must remain. To change the source root use a fresh clone.

The policy lives in the local Git directory under `launch/policy.json`,
outside the tracked tree. Keep it private. Every publishing clone needs
initialization, including upgrades from 0.1.0. An existing release can still
be verified before setup. To keep the previous complete inventory, inspect
`launch init --source site .` and confirm the list.

## Prepare and release a change

For example, on a topic branch with a directory named `public`, commit
the content first. Generate a manifest from that commit, then commit the
manifest. The manifest covers the **whole source** including unselected
files. The local policy determines which verified bytes enter the release.

```sh
git add public
git commit -m 'Prepare static content'
launch manifest --source public > SHA256SUMS && git add SHA256SUMS &&
  git commit -m 'Record source checksums'
git rev-parse HEAD
```

Save the final ID independently after review. Create a two-parent merge
into main, update local main and initialize the policy if necessary.
Set REVIEWED_HEAD to the saved second-parent ID.

```sh
launch scan
launch -n --expect "$REVIEWED_HEAD"
launch -c --expect "$REVIEWED_HEAD"
launch -y
launch -v
```

Review the plan printed by `launch -c` before running `launch -y`.
With no flags, Launch asks before switching. Enter cancels.

**Optional rollback** requires a previous release. Run `launch -r -n` to
rehearse it, then `launch -r` to review and confirm. For separate review
and execution, use `launch -r -c`, inspect the plan, then run `launch -r -y`.
A second rollback returns to the version you just replaced.

Launch compares the source directory and SHA256SUMS to the merge’s second parent.
It stages ordinary files under .git/launch, then atomically replaces
.git/launch/current with a symlink to the staged site. Previous directories
remain on disk. Keep Git history and monitor disk use. Do not serve .git.

## Scope and trust

This is a local reference implementation extracted from my hosted Launch
2.3.0 workflow. It replaces the host journal with one symlink switch.
Verification reads local files. It does not check HTTPS, GitHub reviews,
signatures, browser behavior or the safety of HTML. A matching manifest
can accompany malicious content. Review the actual changes.

Use one trusted operator account, a trusted Git configuration, a local
filesystem and a private state directory. Keep agents away from this account.
A process running as you can approve its own plan or change state. The lock
coordinates Launch processes only. There is no power-loss durability guarantee.
After interruption check current and run `launch -v` before retrying.

Use regular non-executable files, ASCII letters, digits, underscores, hyphens
and non-leading dots. Limits include the manifest in the 32 MiB total,
8 MiB per file, and 500 source files. Keep secrets outside the source directory.

Preview the built-in rocket and cow with `./launch -moo`.

MIT · Moses Muir · [Report security issues privately](mailto:moses@mosesmuir.com)
