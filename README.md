# blip-recover

Find your recovered Blip.TV videos on the Internet Archive.

When Blip.TV shut down in 2015, Archive Team rescued thousands of videos. This tool helps you discover and catalog which of your videos survived—and links you directly to them on archive.org.

## Quick Start

```bash
# Clone the repo
git clone https://github.com/joshwolf/blip-recover.git
cd blip-recover

# Find all your videos by uploader handle
python3 blip_discover_cli.py search --handle Insurgent
# Output: 24/41 videos found on archive.org
```

## Commands

```bash
# Search by uploader handle
python3 blip_discover_cli.py search --handle <handle>

# Verify a specific video exists
python3 blip_discover_cli.py verify --key <video_key>

# Generate a complete recovery report
python3 blip_discover_cli.py report

# Export a gallery manifest of all found videos
python3 blip_discover_cli.py generate-gallery
```

## How It Works

The tool searches archive.org's curated Blip.TV collections for your videos using their original upload keys. It verifies they're accessible and returns direct links to the Internet Archive.

**Example results:**
- Insurgent handle: 24/41 videos recovered
- Ryanne handle: 1/1 video recovered
- JoshWolf handle: 0/20 videos found (reason under investigation)

## Installation

### Requirements
- Python 3.7+
- `requests` library

```bash
pip3 install requests
```

### Optional: Install as Command

If you want to use `blip-discover` from anywhere:

```bash
pip3 install -e .
blip-discover search --handle Insurgent
```

## The Inventory

The `content/blip-tv-inventory.json` file contains 66 videos with:
- Original upload key
- Uploader handle
- Title slug
- Resolution status (found, missing, or pending)

You can edit this file to add your own videos and track them.

## Why This Matters

**Data loss is permanent unless someone rescues it.** Archive Team rescued Blip.TV's content. Volunteer curators indexed the best pieces. But without a search tool, even rescued content feels lost.

This tool proves that **creators can discover their own archived work** directly—no waiting for platforms to resurrect themselves, no hoping your content gets picked. You can search the archive yourself, verify your videos survived, and build a permanent gallery on your own terms.

## Questions?

Email josh@joshwolf.net or open an issue on GitHub.

## Credits

Built on [Archive Team](https://archive.org/about/archive-team.php)'s Blip.TV rescue and the [Internet Archive](https://archive.org/)'s public infrastructure.

## License

MIT. Use it, fork it, improve it.
