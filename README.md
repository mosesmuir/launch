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

## Use your own repository

Keep the executable outside the content repository. Run it from the root
of a trusted, ordinary SHA-1 clone with a local main branch. It never fetches.
On your topic branch, commit site/index.html and a complete SHA256SUMS.

```sh
LC_ALL=C find site -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum > SHA256SUMS
git add site SHA256SUMS
git commit -m 'Prepare static release'
git rev-parse HEAD
```

Save that last ID independently. Merge with a merge commit and update
local main. Inspect the change yourself. Substitute your saved ID below.

```sh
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

Launch compares site/ and SHA256SUMS to the merge’s second parent.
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
8 MiB per file, and 500 site files. Keep secrets outside site/.

Preview the built-in rocket and cow with `./launch -moo`.

MIT · Moses Muir · [Report security issues privately](mailto:moses@mosesmuir.com)
