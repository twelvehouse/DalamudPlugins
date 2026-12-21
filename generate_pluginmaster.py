import json
import os

REPO = os.environ.get("GITHUB_REPOSITORY", "twelvehouse/DalamudPlugins")

MANIFEST_KEYS = [
    "Author",
    "Name",
    "Punchline",
    "Description",
    "Tags",
    "InternalName",
    "Changelog",
    "AssemblyVersion",
    "ApplicableVersion",
    "DalamudApiLevel",
    "IconUrl",
    "ImageUrls",
    "Notice",
    "DownloadLinkInstall",
    "LastUpdate",
]


# metadata.json keys that only affect README.md and never reach pluginmaster.json.
# ReadmeImageUrls is for previews Dalamud's installer would reject (larger than 730x380, or animated).
README_ONLY_KEYS = ["ReadmeImageUrls"]


def main():
    plugins = collect_plugins()
    master = build_master(plugins)
    write_master(master)
    readme_extras = [{k: manifest[k] for k in README_ONLY_KEYS if k in manifest} for manifest in plugins]
    write_readme(master, readme_extras)


def collect_plugins():
    """Collect manifests of all plugins with a manifest.json, written by each plugin's release workflow.

    manifest.json is the plugin's own manifest plus DownloadLinkInstall (its GitHub release asset) and LastUpdate.
    metadata.json holds hand-written overrides.
    """
    result = []
    plugins_root = os.path.join(".", "plugins")
    for name in sorted(os.listdir(plugins_root)):
        manifest_path = os.path.join(plugins_root, name, "manifest.json")
        if not os.path.exists(manifest_path):
            continue
        with open(manifest_path, encoding="utf-8-sig") as f:
            manifest = json.load(f)
        metadata_path = os.path.join(plugins_root, name, "metadata.json")
        if os.path.exists(metadata_path):
            with open(metadata_path, encoding="utf-8") as f:
                manifest.update(json.load(f))
        result.append(manifest)
    return result


def build_master(plugins):
    master = []
    for manifest in plugins:
        entry = {k: manifest[k] for k in MANIFEST_KEYS if k in manifest}
        entry["DownloadLinkUpdate"] = entry["DownloadLinkInstall"]
        entry["DownloadCount"] = 0
        master.append(entry)
    return master


def write_master(master):
    with open("pluginmaster.json", "w", encoding="utf-8") as f:
        json.dump(master, f, indent=4, ensure_ascii=False)
    print(f"Written {len(master)} plugin(s) to pluginmaster.json")


def write_readme(master, readme_extras):
    repo_url = f"https://raw.githubusercontent.com/{REPO}/main/pluginmaster.json"

    sections = []
    for plugin, extras in zip(master, readme_extras):
        name = plugin.get("Name", "")
        version = plugin.get("AssemblyVersion", "")
        punchline = plugin.get("Punchline", "")
        description = plugin.get("Description", "")
        icon_url = plugin.get("IconUrl", "")
        image_urls = extras.get("ReadmeImageUrls") or plugin.get("ImageUrls", [])

        notice = plugin.get("Notice", "")

        # Heading: icon (if available) + name + version (struck through if notice present)
        ver_str = f"~~`v{version}`~~" if notice else f"`v{version}`"
        if icon_url:
            heading = f'### <img src="{icon_url}" width="32" alt=""> &nbsp; {name} &nbsp; {ver_str}'
        else:
            heading = f"### {name} &nbsp; {ver_str}"

        # Description lines
        lines = [heading, ""]
        if notice:
            lines += [f"> **{notice}**", ""]
        if punchline:
            lines.append(punchline)
        if description and description != punchline:
            lines.append(description)
        lines.append("")

        # Preview images (if available)
        if image_urls:
            img_tags = "\n  &nbsp;\n  ".join(
                f'<img src="{url}" width="380" alt="{name} preview">'
                for url in image_urls
            )
            lines.append(f"<p>\n  {img_tags}\n</p>")
            lines.append("")

        sections.append("\n".join(lines))

    plugins_section = "---\n\n" + "\n---\n\n".join(sections) + "\n---" if sections else "*(no plugins yet)*"

    readme = f"""\
# Dalamud Plugin Repository

Custom Dalamud plugin repository by [twelvehouse](https://github.com/twelvehouse).

## Setup

Add the following URL to **Dalamud → Settings → Experimental → Custom Plugin Repositories**:

```
{repo_url}
```

## Plugins

{plugins_section}
"""

    with open("README.md", "w", encoding="utf-8") as f:
        f.write(readme)
    print("Updated README.md")


if __name__ == "__main__":
    main()
