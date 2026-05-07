#!/usr/bin/env python3
"""
Blip.TV Video Discovery Tool - Find and catalog recovered videos.
Searches archive.org for Blip.TV videos that have been rescued.

Usage:
    python blip_discover_cli.py search --handle <handle>
    python blip_discover_cli.py verify --key <video_key>
    python blip_discover_cli.py generate-gallery
    python blip_discover_cli.py report
"""

import json
import argparse
import sys
import requests
from pathlib import Path
from typing import Optional, Dict, List
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class BlipDiscoveryCLI:
    """Search for and catalog recovered Blip.TV videos on archive.org."""

    def __init__(self, inventory_path: str):
        self.inventory_path = Path(inventory_path)

        # Load inventory
        with open(self.inventory_path) as f:
            self.inventory = json.load(f)

        self.videos = self.inventory['videos']
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'BlipTV-Discovery/1.0 (+https://joshwolf.net)'
        })

    def search_archive_org(self, query: str) -> Optional[Dict]:
        """Search archive.org for a video by key."""
        try:
            # Try direct identifier match first
            identifier = query.lower()
            resp = self.session.get(
                f'https://archive.org/metadata/{identifier}',
                timeout=5
            )
            if resp.status_code == 200:
                data = resp.json()
                if 'metadata' in data:
                    return {
                        'identifier': identifier,
                        'title': data['metadata'].get('title', identifier),
                        'mediatype': data['metadata'].get('mediatype'),
                        'collections': data['metadata'].get('collection', []),
                        'url': f'https://archive.org/details/{identifier}',
                    }
        except Exception as e:
            logger.debug(f"Search error for {query}: {e}")

        return None

    def verify_video(self, video_key: str) -> Optional[Dict]:
        """Verify a video exists on archive.org."""
        # Find video in inventory
        video = next((v for v in self.videos if v['key'] == video_key), None)
        if not video:
            logger.warning(f"Video not in inventory: {video_key}")
            return None

        if 'resolved_via' not in video:
            logger.info(f"Video not yet resolved: {video_key}")

            # Try to find it
            logger.info(f"  Searching archive.org...")
            result = self.search_archive_org(video_key)
            if result:
                logger.info(f"  ✓ Found: {result['url']}")
                return result
            else:
                logger.info(f"  ✗ Not found on archive.org")
                return None

        # Already resolved
        resolved = video['resolved_to']
        logger.info(f"✓ Already resolved via {video['resolved_via']}")
        logger.info(f"  URL: {resolved.get('detailsUrl')}")
        return resolved

    def search_by_handle(self, handle: str) -> Dict:
        """Search for all videos from a specific uploader handle."""
        videos_for_handle = [v for v in self.videos if v.get('handle') == handle]

        if not videos_for_handle:
            logger.warning(f"No videos found for handle: {handle}")
            return {'handle': handle, 'total': 0, 'resolved': 0, 'missing': 0, 'videos': []}

        results = []
        for video in videos_for_handle:
            status = 'resolved' if 'resolved_via' in video else 'missing'
            result = {
                'key': video['key'],
                'status': status,
                'title': video.get('title_slug'),
            }

            if 'resolved_via' in video:
                result['method'] = video['resolved_via']
                result['url'] = video['resolved_to'].get('detailsUrl')
            else:
                # Try to find it
                found = self.search_archive_org(video['key'])
                if found:
                    result['found'] = found['url']

            results.append(result)

        resolved = sum(1 for r in results if r['status'] == 'resolved')

        logger.info(f"\n{handle}: {len(results)} videos")
        logger.info(f"  ✓ Resolved: {resolved}")
        logger.info(f"  ✗ Missing: {len(results) - resolved}\n")

        for r in results:
            if r['status'] == 'resolved':
                logger.info(f"  ✓ {r['key']}")
                logger.info(f"    {r['url']}")
            else:
                logger.info(f"  ✗ {r['key']}")
                if 'found' in r:
                    logger.info(f"    Found at: {r['found']}")

        return {
            'handle': handle,
            'total': len(results),
            'resolved': resolved,
            'missing': len(results) - resolved,
            'videos': results
        }

    def generate_gallery(self) -> Dict:
        """Generate a gallery manifest of all accessible videos."""
        resolved = [v for v in self.videos if 'resolved_via' in v]

        gallery = {
            'title': 'Josh Wolf Blip.TV Archive',
            'description': 'Recovered videos from Blip.TV (2005-2015)',
            'total': len(resolved),
            'videos': []
        }

        for video in resolved:
            resolved_to = video.get('resolved_to', {})
            entry = {
                'key': video['key'],
                'title': resolved_to.get('title', video.get('title_slug')),
                'identifier': resolved_to.get('identifier', video['key']),
                'url': resolved_to.get('detailsUrl'),
                'handle': video.get('handle'),
                'upload_date': video.get('upload_date'),
                'method_recovered': video['resolved_via'],
            }
            gallery['videos'].append(entry)

        logger.info(f"✓ Gallery: {len(resolved)} videos")
        return gallery

    def generate_report(self) -> Dict:
        """Generate a comprehensive report."""
        report = {
            'summary': {
                'total_videos': len(self.videos),
                'resolved': sum(1 for v in self.videos if 'resolved_via' in v),
                'missing': sum(1 for v in self.videos if 'resolved_via' not in v),
            },
            'by_method': self.inventory['metadata'].get('by_method', {}),
            'by_handle': {}
        }

        # Group by handle
        for video in self.videos:
            handle = video.get('handle', 'unknown')
            if handle not in report['by_handle']:
                report['by_handle'][handle] = {
                    'total': 0,
                    'resolved': 0,
                    'missing': 0
                }

            report['by_handle'][handle]['total'] += 1
            if 'resolved_via' in video:
                report['by_handle'][handle]['resolved'] += 1
            else:
                report['by_handle'][handle]['missing'] += 1

        logger.info("\n=== BLIP.TV RECOVERY REPORT ===")
        logger.info(f"\nTotal: {report['summary']['total_videos']} videos")
        logger.info(f"  ✓ Resolved: {report['summary']['resolved']}")
        logger.info(f"  ✗ Missing: {report['summary']['missing']}")

        logger.info(f"\nBy recovery method:")
        for method, count in report['by_method'].items():
            logger.info(f"  {method}: {count}")

        logger.info(f"\nBy uploader handle:")
        for handle, stats in sorted(report['by_handle'].items()):
            logger.info(f"  {handle}: {stats['total']} total, {stats['resolved']} resolved, {stats['missing']} missing")

        return report


def main():
    parser = argparse.ArgumentParser(
        description="Discover and catalog Blip.TV videos on archive.org"
    )
    parser.add_argument(
        '--inventory',
        default='./content/blip-tv-inventory.json',
        help='Path to blip-tv-inventory.json'
    )

    subparsers = parser.add_subparsers(dest='command', help='Command to run')

    # search
    search_parser = subparsers.add_parser('search', help='Search for videos by handle')
    search_parser.add_argument('--handle', required=True, help='Uploader handle (e.g., "Insurgent", "JoshWolf")')

    # verify
    verify_parser = subparsers.add_parser('verify', help='Verify a specific video')
    verify_parser.add_argument('--key', required=True, help='Video key to verify')

    # generate-gallery
    subparsers.add_parser('generate-gallery', help='Generate gallery manifest of recovered videos')

    # report
    subparsers.add_parser('report', help='Generate comprehensive recovery report')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    # Initialize CLI
    cli = BlipDiscoveryCLI(args.inventory)

    # Dispatch
    if args.command == 'search':
        cli.search_by_handle(args.handle)
    elif args.command == 'verify':
        result = cli.verify_video(args.key)
        if result:
            logger.info(json.dumps(result, indent=2))
    elif args.command == 'generate-gallery':
        gallery = cli.generate_gallery()
        print(json.dumps(gallery, indent=2))
    elif args.command == 'report':
        cli.generate_report()


if __name__ == '__main__':
    main()
