#!/usr/bin/env python3
"""Copyright (c) 2026 Joerg Harzmann. Mutate only this container's new image file.

Called by the gated Windows builder, never a physical block-device installer.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import time
import zipfile

WORK = Path('/work')
ROOT = WORK / 'root'
IMAGE = WORK / 'elena-pi-b-lan.img'
CENTRAL = (WORK / 'central-provision.json').exists()


def run(*args, **kw):
    print('IMAGE_STAGE', args[0], flush=True)
    return subprocess.run(list(map(str, args)), check=True, **kw)


def arm(*args, **kw):
    # Docker Desktop's existing binfmt handler executes the ARMv6 userspace.
    # PRoot plus that handler can resolve files against the builder instead.
    return run('chroot', ROOT,
               '/usr/bin/env', 'DEBIAN_FRONTEND=noninteractive', 'LC_ALL=C',
               'QEMU_CPU='+('cortex-a7' if CENTRAL else 'arm1176'), 'PYTHONDONTWRITEBYTECODE=1',
               'ELENA_ARM_TARGET='+('pi3' if CENTRAL else ''), *args,
               env=dict(os.environ, QEMU_CPU='cortex-a7' if CENTRAL else 'arm1176'), **kw)


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''): h.update(b)
    return h.hexdigest()


def main():
    assert WORK.resolve() == WORK and not IMAGE.exists(), 'Fresh owned output required'
    source = WORK / 'base.img.xz'
    expected = (WORK / 'base.sha256').read_text().strip()
    assert sha(source) == expected, 'Official OS compressed checksum differs'
    with IMAGE.open('xb') as f:
        run('xz', '-dc', source, stdout=f)
    with IMAGE.open('r+b') as f:
        header = bytearray(f.read(512)); assert header[510:512] == b'\x55\xaa'
        first = struct.unpack_from('<I', header, 446 + 8)[0]
        boot_size = struct.unpack_from('<I', header, 446 + 12)[0]
        root_start = struct.unpack_from('<I', header, 462 + 8)[0]
        assert header[446 + 4] in (0x0b, 0x0c) and header[462 + 4] == 0x83
        assert 0 < first < root_start
        size = 4 * 1024 ** 3
        struct.pack_into('<I', header, 462 + 12, size // 512 - root_start)
        f.seek(0); f.write(header); f.truncate(size)
    loop = subprocess.check_output(['losetup', '--find', '--show', '--offset', str(root_start * 512), str(IMAGE)], text=True).strip()
    assert loop.startswith('/dev/loop') and loop[9:].isdigit()
    boot_loop = subprocess.check_output(['losetup', '--find', '--show', '--offset', str(first * 512), '--sizelimit', str(boot_size * 512), str(IMAGE)], text=True).strip()
    assert boot_loop.startswith('/dev/loop') and boot_loop[9:].isdigit() and boot_loop != loop
    ROOT.mkdir(); mounted = boot_mounted = False; virtual_mounts = []
    try:
        r = subprocess.run(['e2fsck', '-pf', loop])
        assert r.returncode in (0, 1)
        run('resize2fs', loop)
        run('mount', loop, ROOT); mounted = True
        boot = ROOT / 'boot/firmware'; boot.mkdir(parents=True, exist_ok=True)
        run('mount', boot_loop, boot); boot_mounted = True
        for name in ('dev', 'proc'):
            run('mount', '--bind', '/' + name, ROOT / name); virtual_mounts.append(ROOT / name)
        arm('/bin/uname', '-m')
        # Never inherit host DNS secrets or nameserver addresses in the image.
        resolver = ROOT / 'etc/resolv.conf'
        resolver_saved = WORK / 'resolv-original'
        if resolver.is_symlink():
            target = os.readlink(resolver); resolver.unlink()
        else:
            target = None
            if resolver.exists(): shutil.copyfile(resolver, resolver_saved)
        shutil.copyfile('/etc/resolv.conf', resolver)
        policy = ROOT / 'usr/sbin/policy-rc.d'
        assert not policy.exists(), 'Do not replace an existing policy'
        policy.write_text('#!/bin/sh\nexit 101\n'); policy.chmod(0o755)
        apt = ROOT / 'etc/apt/apt.conf.d/99elena-build'
        apt.write_text('Acquire::http::Dl-Limit "2048";\nAcquire::Retries "3";\n')
        arm('/usr/bin/apt-get', 'update')
        arm('/usr/bin/apt-get', 'install', '-y', '--no-install-recommends',
            'g++', 'python3', 'python3-serial', 'python3-websockets', 'ca-certificates',
            'sqlite3', 'systemd-timesyncd', 'iproute2', 'kmod', 'openssh-server', 'avahi-daemon')
        destination = ROOT / 'opt/elena-simulator'; destination.mkdir(parents=True)
        with zipfile.ZipFile(WORK / 'release.zip') as archive:
            for name in archive.namelist():
                assert not name.startswith('/') and '..' not in Path(name).parts
            archive.extractall(destination)
        arm('/usr/bin/python3', '/opt/elena-simulator/verify_release.py')
        arm('/usr/bin/python3', '/opt/elena-simulator/build_native.py', '--output', '/opt/elena-simulator/build')
        for name in ('elena-simulator', 'elena-voice-lab'):
            arm('/usr/sbin/useradd', '--system', '--home-dir', '/var/lib/' + name, '--shell', '/usr/sbin/nologin', name)
            arm('/usr/bin/install', '-d', '-m', '0700', '-o', name, '-g', name, '/var/lib/' + name)
        arm('/usr/sbin/usermod', '-a', '-G', 'dialout', 'elena-simulator')
        arm('/usr/bin/python3', '/opt/elena-simulator/app.py', '--init-config')
        arm('/usr/bin/chown', 'elena-simulator:elena-simulator', '/var/lib/elena-simulator/config.json')
        record = json.loads((destination / 'release-manifest.json').read_text())['identity']
        receipt = dict(identity=record, native_sha256=sha(destination / 'build/libelena_lifts.so'),
                       voice_sha256=sha(destination / 'build/libelena_voice.so'), machine='armv6l')
        (destination / 'build/build-receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
        arm('/usr/bin/python3', '/opt/elena-simulator/voice/probe.py', '--verify-only')
        for name in ('elena-simulator.service', 'elena-service-ap.service', 'elena-service-ap.path', 'elena-vcan.service'):
            shutil.copyfile(destination / name, ROOT / 'etc/systemd/system' / name)
        shutil.copyfile(destination / 'voice/elena-voice-lab.service', ROOT / 'etc/systemd/system/elena-voice-lab.service')
        # Offline enable only the simulator and opt-in AP request watcher.
        arm('/usr/bin/systemctl', '--root', '/', 'enable', 'elena-simulator.service', 'elena-service-ap.path', 'ssh.service', 'systemd-timesyncd.service', 'avahi-daemon.service')
        arm('/usr/sbin/useradd', '-m', '-s', '/bin/bash', '-G', 'sudo,dialout', 'elena')
        # OS login is key-only. The standard web password is a separate setting.
        pub = (WORK / 'authorized_key.pub').read_text().strip()
        assert pub.startswith('ssh-ed25519 ') and len(pub.split()) >= 2
        ssh = ROOT / 'home/elena/.ssh'; ssh.mkdir(mode=0o700)
        (ssh / 'authorized_keys').write_text(pub + '\n'); (ssh / 'authorized_keys').chmod(0o600)
        arm('/usr/bin/chown', '-R', 'elena:elena', '/home/elena/.ssh')
        sudo = ROOT / 'etc/sudoers.d/010-elena-lab'; sudo.write_text('elena ALL=(ALL) NOPASSWD: ALL\n'); sudo.chmod(0o440)
        (ROOT / 'etc/ssh/sshd_config.d/20-elena-lab.conf').write_text('PasswordAuthentication no\nKbdInteractiveAuthentication no\nPermitRootLogin no\n')
        (ROOT / 'etc/hostname').write_text('elena-pi-b-lab\n')
        hosts = ROOT / 'etc/hosts'; hosts.write_text(hosts.read_text().replace('raspberrypi', 'elena-pi-b-lab'))
        # Provisioned account prevents first-boot user wizard. Keep OS resizing.
        for base in ('multi-user.target.wants', 'graphical.target.wants'):
            link = ROOT / 'etc/systemd/system' / base / 'userconfig.service'
            if link.is_symlink(): link.unlink()
        (boot / 'ssh').touch()
        if CENTRAL:
            from central_install import install
            install(ROOT, WORK, arm, sha)
        policy.unlink(); apt.unlink(); resolver.unlink()
        if target is not None: resolver.symlink_to(target)
        elif resolver_saved.exists(): shutil.copyfile(resolver_saved, resolver)
        (ROOT / 'etc/machine-id').write_text('')
        for p in (ROOT / 'etc/ssh').glob('ssh_host_*'):
            if p.is_file(): p.unlink()
        for name in ('var/lib/systemd/random-seed', 'var/lib/dbus/machine-id'):
            p = ROOT / name
            if p.is_file() and not p.is_symlink(): p.unlink()
        # Preserve a self-checkable exact installed application, including binaries.
        installed = {p.relative_to(destination).as_posix(): sha(p) for p in destination.rglob('*') if p.is_file()}
        report = dict(schema=1, base_sha256=expected, identity=record, installed=installed,
                      lan='DHCP', hostname='elena-pi-b-lab', voice_service_enabled=False,
                      pilot_credentials_embedded=False, physical_boot_tested=False)
        if CENTRAL:
            report.update(profile='pi3b-central82',hostname='elena-central',voice_service_enabled=True,
                          pilot_credentials_embedded=True,wlan='builtin client + RT3070 service AP')
        (ROOT / 'etc/elena-image.json').write_text(json.dumps(report, indent=2) + '\n')
        (WORK / 'installed.json').write_text(json.dumps(report, indent=2))
        shutil.copyfile(destination / 'build/libelena_lifts.so', WORK / 'libelena_lifts.so')
        shutil.copyfile(destination / 'build/libelena_voice.so', WORK / 'libelena_voice.so')
        if CENTRAL:shutil.copyfile(destination / 'build/libelena_central.so', WORK / 'libelena_central.so')
        run('sync')
    finally:
        for path in reversed(virtual_mounts): run('umount', path)
        if boot_mounted: run('umount', ROOT / 'boot/firmware')
        if mounted: run('umount', ROOT)
        run('losetup', '-d', boot_loop)
        run('losetup', '-d', loop)
    # Read a fresh mapping of the finished image, no acceptance of staging files.
    loop = subprocess.check_output(['losetup', '--find', '--show', '--read-only', '--offset', str(root_start * 512), str(IMAGE)], text=True).strip()
    try:
        run('e2fsck', '-fn', loop)
        run('mount', '-o', 'ro,noload', loop, ROOT)
        try:
            actual = ROOT / 'opt/elena-simulator'
            assert {p.relative_to(actual).as_posix(): sha(p) for p in actual.rglob('*') if p.is_file()} == installed
            with zipfile.ZipFile(WORK / 'reconstructed-release.zip', 'w', zipfile.ZIP_DEFLATED) as z:
                manifest = json.loads((actual / 'release-manifest.json').read_text())
                for name in [*manifest['files'], 'release-manifest.json']: z.write(actual / name, name)
            report['final_image_application_verified'] = True
            report['image_sha256'] = sha(IMAGE)
            (WORK / 'image-verification.json').write_text(json.dumps(report, indent=2))
        finally: run('umount', ROOT)
    finally: run('losetup', '-d', loop)
    run('xz', '-T2', '-3', '-k', IMAGE)
    print('IMAGE_STAGE complete', flush=True)


if __name__ == '__main__': main()
