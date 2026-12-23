
import os
import shutil
import tempfile
import zipfile
import urllib.request

from urllib.parse import urlparse
from git import Repo


def clone_repository(url):
    parsed = urlparse(url)
    parts = parsed.path.strip("/").split("/")

    if len(parts) < 2:
        raise Exception("Invalid GitHub repository URL.")

    owner = parts[0]
    repo = parts[1].removesuffix(".git")

    branch = "main"
    subfolder = None

    if len(parts) >= 4 and parts[2] == "tree":
        branch = parts[3]

        if len(parts) > 4:
            subfolder = "/".join(parts[4:])

    clean_url = f"https://github.com/{owner}/{repo}.git"

    temp_dir = tempfile.mkdtemp(prefix="leaklens_")

    try:
        print("Trying Git clone...")

        Repo.clone_from(
            clean_url,
            temp_dir,
            depth=1,
            branch=branch
        )

    except Exception:
        print("Git failed. Trying ZIP download...")

        shutil.rmtree(temp_dir, ignore_errors=True)
        temp_dir = tempfile.mkdtemp(prefix="leaklens_")

        try:
            zip_url = (
                f"https://codeload.github.com/"
                f"{owner}/{repo}/zip/refs/heads/{branch}"
            )

            zip_path = os.path.join(temp_dir, "repo.zip")

            request = urllib.request.Request(
                zip_url,
                headers={"User-Agent": "LeakLens"}
            )

            with urllib.request.urlopen(request, timeout=60) as response:
                with open(zip_path, "wb") as file:
                    file.write(response.read())

            with zipfile.ZipFile(zip_path, "r") as archive:
                archive.extractall(temp_dir)

            os.remove(zip_path)

            folders = [
                os.path.join(temp_dir, name)
                for name in os.listdir(temp_dir)
                if os.path.isdir(os.path.join(temp_dir, name))
            ]

            if not folders:
                raise Exception("Repository ZIP is empty.")

            temp_dir = folders[0]

        except Exception as error:
            shutil.rmtree(
                os.path.dirname(temp_dir)
                if os.path.basename(temp_dir).startswith("leaklens_")
                else temp_dir,
                ignore_errors=True
            )
            raise Exception(f"GitHub download failed: {error}")

    if subfolder:
        folder_path = os.path.join(temp_dir, subfolder)

        if not os.path.isdir(folder_path):
            raise Exception(f"Folder not found: {subfolder}")

        return folder_path

    return temp_dir
