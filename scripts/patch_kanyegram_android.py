#!/usr/bin/env python3
"""Patch the compatible Android client for one KanyeGram/Telesrv deployment."""
import argparse
import hashlib
import json
import re
from pathlib import Path

from cryptography.hazmat.primitives import serialization


def tl_bytes(value: bytes) -> bytes:
    if len(value) < 254:
        encoded = bytes((len(value),)) + value
    else:
        encoded = bytes((254,)) + len(value).to_bytes(3, "little") + value
    return encoded + b"\x00" * ((-len(encoded)) % 4)


def rsa_fingerprint(pem: str) -> int:
    key = serialization.load_pem_public_key(pem.encode("ascii"))
    numbers = key.public_numbers()
    modulus = numbers.n.to_bytes((numbers.n.bit_length() + 7) // 8, "big")
    exponent = numbers.e.to_bytes((numbers.e.bit_length() + 7) // 8, "big")
    digest = hashlib.sha1(tl_bytes(modulus) + tl_bytes(exponent)).digest()
    return int.from_bytes(digest[-8:], "little")


def replace_once(text: str, pattern: str, replacement: str, label: str) -> str:
    updated, count = re.subn(pattern, lambda _: replacement, text, count=1, flags=re.S)
    if count != 1:
        raise SystemExit(f"Could not safely patch {label}: expected one match, found {count}")
    return updated


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--app-dir", required=True, type=Path)
    parser.add_argument("--host", required=True)
    parser.add_argument("--port", required=True, type=int)
    parser.add_argument("--server-info", required=True, type=Path)
    args = parser.parse_args()

    if not re.fullmatch(r"[A-Za-z0-9.-]+", args.host):
        raise SystemExit("Server host must be an IPv4 address or DNS name (no scheme or port)")
    if not 1 <= args.port <= 65535:
        raise SystemExit("Invalid MTProto port")

    info = json.loads(args.server_info.read_text())
    pem = info.get("rsa_public_key_pem", "")
    dc_id = int(info.get("dc_id", 0))
    if not pem.startswith("-----BEGIN RSA PUBLIC KEY-----") or dc_id != 2:
        raise SystemExit(f"Unsupported server descriptor: expected RSA key and DC 2, got DC {dc_id}")
    fingerprint = rsa_fingerprint(pem)

    handshake = args.app_dir / "TMessagesProj/jni/tgnet/Handshake.cpp"
    source = handshake.read_text()
    escaped_pem = pem.strip().replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    block = (
        f'serverPublicKeys.emplace_back("{escaped_pem}");\n'
        f'                serverPublicKeysFingerprints.push_back(0x{fingerprint:016x});'
    )
    source = replace_once(
        source,
        r'serverPublicKeys\\.emplace_back\\("-----BEGIN RSA PUBLIC KEY-----\\\\n".*?serverPublicKeysFingerprints\\.push_back\\(0x[0-9a-fA-F]+\\);',
        block,
        "server RSA public key",
    )
    handshake.write_text(source)

    connections = args.app_dir / "TMessagesProj/jni/tgnet/ConnectionsManager.cpp"
    source = connections.read_text()
    source = replace_once(
        source,
        r'TcpAddress\\("10\\.172\\.61\\.102",\\s*2398,\\s*TcpAddressFlagStatic,\\s*""\\)',
        f'TcpAddress("{args.host}", {args.port}, TcpAddressFlagStatic, "")',
        "MTProto endpoint",
    )
    connections.write_text(source)

    props = args.app_dir / "gradle.properties"
    source = props.read_text()
    source = re.sub(r"^APP_PACKAGE=.*$", "APP_PACKAGE=com.kanyegram.android", source, flags=re.M)
    source = re.sub(r"^APP_VERSION_CODE=.*$", "APP_VERSION_CODE=1", source, flags=re.M)
    source = re.sub(r"^APP_VERSION_NAME=.*$", "APP_VERSION_NAME=1.0.0", source, flags=re.M)
    source = source.replace("org.gradle.jvmargs=-Xmx8g", "org.gradle.jvmargs=-Xmx4g")
    props.write_text(source)

    app_gradle = args.app_dir / "TMessagesProj_App/build.gradle"
    source = app_gradle.read_text()
    source = source.replace(
        'abiFilters "armeabi-v7a", "arm64-v8a", "x86", "x86_64"',
        'abiFilters "arm64-v8a"',
    )
    app_gradle.write_text(source)

    firebase = args.app_dir / "TMessagesProj/google-services.json"
    if firebase.exists():
        source = firebase.read_text()
        source = source.replace("org.telegram.messenger.beta", "com.kanyegram.android.beta")
        source = source.replace("org.telegram.messenger", "com.kanyegram.android")
        firebase.write_text(source)

    patched_names = 0
    for strings in (args.app_dir / "TMessagesProj/src/main/res").glob("values*/strings.xml"):
        source = strings.read_text()
        updated = re.sub(r'(<string\\s+name="AppName">).*?(</string>)', r'\\1KanyeGram\\2', source, count=1)
        updated = re.sub(r'(<string\\s+name="AppNameBeta">).*?(</string>)', r'\\1KanyeGram Beta\\2', updated, count=1)
        if updated != source:
            strings.write_text(updated)
            patched_names += 1

    if patched_names == 0:
        raise SystemExit("Could not find app name resources")
    print(f"Patched KanyeGram endpoint {args.host}:{args.port}, DC {dc_id}, RSA fingerprint 0x{fingerprint:016x}")
    print(f"Updated app names in {patched_names} locale resource file(s); ARM64-only build selected.")


if __name__ == "__main__":
    main()
