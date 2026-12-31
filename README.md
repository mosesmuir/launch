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

## Pick a source and its allowed files

Run Launch from the root of a trusted SHA-1 Git clone. Keep the executable
outside the content repository and on your PATH. It never fetches. Setup
reads the committed tree on **local main**, including nested directories.
Uncommitted edits and untracked files are invisible.

For guided setup run `launch init`. Enter a source directory such as
`public`, then type `index.html docs assets` to select a file and two
directories. Check the expanded list. Pressing Enter at confirmation cancels.

For scripts, choose **one** equivalent starting point. These commands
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
launch -r
```

With no flags, Launch asks before switching. Enter cancels. The two-step
alternative saves a single-use plan for five minutes. Rollback can also
be split into `launch -r -c` and `launch -r -y`. Rolling back again
returns to the version you just replaced.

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
