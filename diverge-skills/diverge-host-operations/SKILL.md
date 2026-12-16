---
name: diverge-host-operations
description: Operating a self-hosted Diverge host — the three host conditions that stop a provider from running any container (the provider must be root, podman must be >= 6.0.0, and podman's storage must be on XFS mounted with prjquota), the exact error each one prints, the loopback-backed XFS volume that satisfies the third on a single-disk machine, moving where a provider keeps podman's storage with `provider podman storage_path set|delete` and recovering from the `database static dir … does not match our static dir …` crash-loop a move leaves behind, mounting it persistently so it is in place before the provider starts, and why `sudo diverge` answers `command not found`. Load it when installing Diverge on a Linux host, when a provider connects and advertises `containers` but every container fails to start, or when changing where a provider keeps podman's storage.
---

# Operating a Diverge host

A provider can connect to the daemon, report itself `connected`, advertise `containers` with its
platforms, and still fail to start every container it is asked for. Three host conditions cause that,
and all three fail per container rather than at start, so each looks like a Diverge bug and is not.
Check them before anything else.

Everything below is the host and the container runtime. For the requests themselves load `diverge`
and the skill it names.

## The three gates

### 1. The provider runs containers only as root

As a normal user it exits with

```
the deployer could not be made: the provider is not root, and podman on this host is run as the provider
```

Have it run as root from a system unit; the daemon, the viewer and the CLI can stay the user's, on the
same config root. The unit is `Type=simple`, `User=root`,
`ExecStart=<absolute path to diverge-provider> --config <config root>`, `Environment=PATH=` a normal
system `PATH` (it shells out to podman), `Restart=on-failure`. `--config` goes **before** the
subcommand, never after.

A provider given no separate config root uses the user's, so an identity signed in as that user is
available to it: the provider's subject does not need a second login.

### 2. podman must be >= 6.0.0

The provider checks at every start and refuses an older one, naming the version it found. Distribution
packages lag — Ubuntu 26.04 ships 5.7.0 — so install 6.x from its own release and verify the packages
against that release's checksum file before installing them.

### 3. podman's storage must be on XFS mounted with `prjquota`

Diverge enforces each container's `disk` limit with overlay `size` and `inodes`, and overlay supports
those options only on XFS. On any other backing filesystem every container start fails (podman exit
125):

```
[graphdriver] prior storage driver overlay failed: storage option overlay.size and overlay.inodes
only supported for backingFS XFS. Found extfs
Error: configure storage: storage option overlay.size and overlay.inodes only supported for
backingFS XFS. Found extfs
```

A default Ubuntu install puts `/` on ext4, so this is the ordinary case and not an edge one: a host
that satisfied gates 1 and 2 still runs nothing until this is fixed.

On a single-disk host a loopback-backed XFS filesystem is enough, and costs nothing until containers
write to it:

```bash
truncate -s 300G /var/lib/diverge-podman.img      # sparse
mkfs.xfs /var/lib/diverge-podman.img              # needs xfsprogs
mkdir -p /var/lib/diverge-podman
mount -o loop,prjquota /var/lib/diverge-podman.img /var/lib/diverge-podman
echo '/var/lib/diverge-podman.img /var/lib/diverge-podman xfs loop,prjquota 0 0' >> /etc/fstab
```

`prjquota` is the part that matters: it is what overlay `size` is enforced through. Mount it
persistently, as above, so it is in place before the provider starts at boot — a provider that starts
against an unmounted directory meets the same overlay error.

Verify before going further:

```
findmnt -no SOURCE,TARGET,FSTYPE,OPTIONS /var/lib/diverge-podman
# /dev/loop0 /var/lib/diverge-podman xfs rw,relatime,inode64,logbufs=8,logbsize=32k,prjquota
```

## Moving where a provider keeps podman's storage

`provider podman storage_path set <dir>` is how a provider is pointed at the XFS volume above. The
provider must not be running: a write to a provider setting is refused while it runs, so stop the
unit, write the setting, start the unit again.

**A move leaves podman's database naming the old path.** The copy carries `db.sql`, which records the
absolute static dir it was made with, and the provider then crash-loops (`Restart=on-failure`, every
five seconds):

```
Error: the deployer could not be made: podman could not be asked: podman refused, exit status: 125:
Error: database static dir "<old>/libpod" does not match our static dir "<new>/libpod":
database configuration mismatch
```

`provider podman storage_path delete` is the recovery the command's own message points at, and it has
two traps of its own:

- It refuses while the target is a mount:
  `these are still mounted, and must be unmounted first: <dir>`. It will not wipe a mounted
  filesystem.
- Unmounting and then deleting removes the **empty directory underneath the mount**. The XFS
  filesystem is untouched, and its stale `db.sql` comes back intact on remount, so the provider
  crash-loops exactly as before. (Confirm it: the `db.sql` at the new path still carries the old
  path, with the mtime of the move.)

Destroy the data rather than the directory — unmount, remake the filesystem, remount, start:

```bash
systemctl stop diverge-provider
umount /var/lib/diverge-podman
mkfs.xfs -f /var/lib/diverge-podman.img
mount -o loop,prjquota /var/lib/diverge-podman.img /var/lib/diverge-podman
systemctl start diverge-provider
```

The provider then builds a new database naming the new path. Nothing in the Diverge image Store or in
volumes is touched by this: those are separate paths under the config root, and only podman's own
container and image cache lives at the storage path.

## An elevated shell resets `PATH`

`storage_path` is written as root, and `sudo diverge …` answers

```
sudo: 'diverge': command not found
```

because `sudo` resets `PATH` to `secure_path`. Invoke the CLI by its absolute path, with `--config`
before the subcommand:

```bash
sudo /home/<user>/.diverge/bin/diverge --config /home/<user>/.diverge provider podman storage_path set /var/lib/diverge-podman
```

## Done looks like

`systemctl is-active` reads `active`, the provider's record is `connected` with `containers` naming
its platforms and `images.store` naming its build platforms, and a container start succeeds — the
first tool or agent a message brings up is the proof, since nothing above runs a container until
something asks for one.

## When this task is done

Load the `diverge` skill again before the next Diverge task: it is the index, and it says which skill
that task needs.
