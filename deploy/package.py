"""Create a deployment archive without local credentials or testing tools."""

import argparse
import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = [
    ".env.example",
    ".dockerignore",
    "Dockerfile",
    "README.md",
    "requirements.txt",
    "compose.oracle.yml",
    "deploy/Caddyfile",
    "deploy/Dockerfile",
    "deploy/LanguageTool.Dockerfile",
    "deploy/Dockerfile.dockerignore",
    "deploy/ORACLE.md",
    "web/package.json",
    "web/package-lock.json",
    "web/index.html",
    "web/vite.config.js",
    "web/public/mark.svg",
    "web/public/robots.txt",
    "web/public/rolevellum-preview.png",
    "backend/schema.sql",
]


def package(render=False):
    files = [ROOT / f for f in FILES]
    files.extend(
        path for path in (ROOT / "backend").rglob("*.py") if "tests" not in path.parts
    )
    files.extend(
        path
        for path in (ROOT / "web/src").rglob("*")
        if path.suffix in {".jsx", ".js", ".css", ".svg"}
    )
    if render:
        files = [
            f
            for f in files
            if f.name
            not in {
                "compose.oracle.yml",
                "Caddyfile",
                "Dockerfile",
                "Dockerfile.dockerignore",
                "LanguageTool.Dockerfile",
                "ORACLE.md",
            }
        ]
        files.extend(
            ROOT / f
            for f in (
                ".gitignore",
                "render.yaml",
                "deploy/Render.Dockerfile",
                "deploy/Render.Dockerfile.dockerignore",
                "deploy/minilm.py",
                "deploy/RENDER.md",
                "web/.env.example",
            )
        )
    for path in files:
        if (
            not path.is_file()
            or path.is_symlink()
            or not path.resolve().is_relative_to(ROOT)
        ):
            raise ValueError(path)
    if render:
        with zipfile.ZipFile(
            ROOT / "rolevellum-render.zip", "w", compression=zipfile.ZIP_DEFLATED
        ) as archive:
            for path in sorted(files):
                archive.write(path, path.relative_to(ROOT))
        print(f"Packaged {len(files)} files for Render.")
        return
    with tarfile.open(ROOT / "rolevellum-oci.tar.gz", "w:gz") as bundle:
        for path in sorted(files):
            bundle.add(path, arcname=path.relative_to(ROOT), recursive=False)
    print(f"Packaged {len(files)} files.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--render", action="store_true")
    package(parser.parse_args().render)
