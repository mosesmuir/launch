# Launch

Review a static site release from the terminal. Launch checks a Git merge,
copies the files you approved into a local release directory, and switches
a single symlink. You can roll back without rewriting Git history.

I built Launch so I could publish from my phone. An agent could draft a page
and open a pull request. I wanted the last decision to stay with me.
[Lab 000](https://mosesmuir.com/labs/#lab-000-notes) describes the hosted
publisher. **This edition runs locally.** It never uploads files or contacts
a web server.

## Try it offline

Launch uses Linux, Python 3.9+ at `/usr/bin/python3` and Git 2.28+ at
`/usr/bin/git`. The demo also uses Bash, GNU coreutils, grep and sed.
Run these commands from the Launch clone.

```sh
./launch --help
./demo
./demo --test
```

The demo builds a temporary repository, publishes two versions, restores the
first and verifies its bytes. It removes the temporary repository on exit.
The test run checks each expected `STOP` message. Look for `PASS` at the end.

For additional tests of the confirmation prompt, lock, file inventory and
reviewed commit, run `/usr/bin/python3 -I tests/test_launch.py -v`.
These tests use temporary repositories and the Python standard library.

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
| `-y`, `--yes` | Consume the saved plan. Switch only if it still matches. |
| `--expect SHA` | Require the reviewed 40-character second-parent ID for a forward release. |
| `-r`, `--rollback` | Restore previous content. Can be paired with one of `-n`, `-c` or `-y`. |
| `-v`, `--verify` | Check the current local release against Git. Run alone. |
| `-moo`, `--moo` | Preview the rocket and cow. Run alone. |
| `-h`, `--help` / `--version` | Print help or the version and exit. |

## Pick a source and its allowed files

Put a trusted copy of the executable on your PATH, outside the content
repository. Run it at the root of a complete SHA-1 clone of your site.
Launch reads the committed tree on **local main**, including nested
directories. It ignores uncommitted edits and untracked files.

For guided setup run `launch init`. Enter a source directory such as
`public`, then type `index.html docs assets` to select a file and two
directories. Check the expanded list. Pressing Enter at confirmation cancels.

For scripts, choose one starting point. Both save a local selection without
publishing or prompting.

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
Removing a path affects the next release. The live file and older snapshots
remain on disk. Verification checks the active release and reports any
difference between its selection and the current policy. Rollback stops
if it would restore a revoked path. At least one file must remain. To
change the source root use a fresh clone.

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
git add public &&
  git commit -m 'Prepare static content' &&
  tmp=$(mktemp ./checksums.XXXXXXXX) &&
  launch manifest --source public > "$tmp" &&
  mv -T "$tmp" SHA256SUMS &&
  git add SHA256SUMS &&
  git commit -m 'Record source checksums' &&
  git rev-parse HEAD
```

Review the final topic commit and save its full ID independently. Merge
the topic into main with a merge commit. Update local main and initialize
the policy if necessary. Launch requires a two-parent merge. Set
`REVIEWED_HEAD` to the saved 40-character lowercase ID.

Rehearse the release, then save a plan. Check the merge ID, source,
target and each added (`A`), modified (`M`) or deleted (`D`) path.

```sh
launch scan &&
  launch -n --expect "$REVIEWED_HEAD" &&
  launch -c --expect "$REVIEWED_HEAD"
```

After review, apply the plan within five minutes and verify the result.

```sh
launch -y && launch -v
```

Once Launch reads a plan for execution, it consumes it even if validation
fails. Run `launch -c` again to review a fresh plan. Starting another
release review replaces the previous one. With no flags, Launch asks
before switching. Enter cancels. Without `--expect`, inspect the displayed
second-parent ID yourself.

**Optional rollback** requires a previous release. Run `launch -r -n` to
rehearse it, then `launch -r` to review and confirm. For separate review
and execution, use `launch -r -c`, inspect the plan, then run `launch -r -y`.
A second rollback returns to the version you just replaced.

Launch checks that the merge and its second parent agree on the complete
source tree and `SHA256SUMS`. It stages files under `.git/launch`, checks
the staged copy and rechecks the live release before atomically switching
`.git/launch/current`. Verification rejects extra files, unexpected directories,
links and executable files. Keep the Git objects for prior releases and
monitor disk use. **Never expose the Git directory through a web server.**

## Scope and trust

A checksum tells you whether the bytes match. The local policy tells you
which paths can ship. Neither checks what the HTML does. Review the actual
changes. Launch does not check GitHub approvals, commit signatures, HTTPS
responses or browser behavior.

Use one trusted operator account, a trusted Git configuration, a local
filesystem and a private state directory. Keep agents away from this account.
A process running as you can approve its own plan or change state. The lock
coordinates Launch processes only. There is no power-loss durability guarantee.
After interruption check current and run `launch -v` before retrying.

All files under the source directory must be regular and non-executable.
Use ASCII letters, digits, underscores, hyphens and non-leading dots. The
limits are 500 source files, 8 MiB per file and 32 MiB including the manifest.
Keep secrets outside the source directory. Unselected files still appear
in Git and the manifest.

Preview the built-in rocket and cow with `./launch -moo`.

MIT · Moses Muir · [Report security issues privately](mailto:moses@mosesmuir.com)
