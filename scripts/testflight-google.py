"""Install only the Google iOS client ID in the unsigned app on the signing runner."""
import os
from pathlib import Path
import plistlib
import sys

from project_config import validate_client


def configure_archive(app: Path, client_id: str) -> None:
    client_id = validate_client(client_id)
    connection = app / "Connection.plist"
    if connection.exists() or connection.is_symlink():
        raise ValueError("Unexpected bundled companion configuration")
    info_file = app / "Info.plist"
    if any(path.is_symlink() for path in (info_file, app, *list(app.parents)[:3])):
        raise ValueError("Unexpected symbolic link in archive")
    info = plistlib.loads(info_file.read_bytes())
    if info.get("ITSAppUsesNonExemptEncryption") is not False:
        raise ValueError("Review the archive's encryption declaration before uploading")
    google, = (entry for entry in info["CFBundleURLTypes"] if entry.get("CFBundleURLName") == "GoogleSignIn")
    if google["CFBundleURLSchemes"] != ["betteryoutube-google-unconfigured"]:
        raise ValueError("Unexpected Google callback scheme")
    callback = ".".join(reversed(client_id.split(".")))
    google["CFBundleURLSchemes"] = [callback]
    info_file.write_bytes(plistlib.dumps(info, fmt=plistlib.FMT_BINARY))
    expected = {"GoogleClientID": client_id}
    connection.write_bytes(plistlib.dumps(expected, fmt=plistlib.FMT_BINARY))
    if plistlib.loads(connection.read_bytes()) != expected or plistlib.loads(info_file.read_bytes()) != info:
        raise ValueError("Unable to verify the sign-in configuration")


if __name__ == "__main__":
    configure_archive(Path(sys.argv[1]), os.environ["GOOGLE_CLIENT_ID"])
