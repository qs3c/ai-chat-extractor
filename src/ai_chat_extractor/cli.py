"""
Command-line interface for AI Chat Extractor.
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from .core.models import Conversation
from .core.exporter import get_exporter
from .providers.claude_code import ClaudeCodeProvider
from .providers.codex import CodexProvider
from .providers.antigravity import AntigravityProvider
from .providers.gemini_cli import GeminiCliProvider


def get_all_providers():
    """Get all available providers."""
    return [
        ClaudeCodeProvider(),
        CodexProvider(),
        GeminiCliProvider(),
        AntigravityProvider(),
    ]


def get_available_providers():
    """Get providers that have data available."""
    return [p for p in get_all_providers() if p.is_available()]


def list_providers():
    """List all providers and their availability."""
    print("\nAvailable AI Chat Providers:")
    print("=" * 50)

    for provider in get_all_providers():
        status = "Available" if provider.is_available() else "Not found"
        data_path = provider.get_data_path()
        path_str = str(data_path) if data_path else "N/A"

        print(f"\n  {provider.display_name}")
        print(f"    Status: {status}")
        print(f"    Data path: {path_str}")

    print()


def list_sessions(provider_name: Optional[str] = None, limit: Optional[int] = None):
    """List sessions from specified or all providers."""
    providers = get_available_providers()

    if provider_name:
        providers = [p for p in providers if p.name == provider_name]
        if not providers:
            print(f"Provider '{provider_name}' not found or has no data.")
            return

    for provider in providers:
        sessions = provider.find_sessions()
        if limit:
            sessions = sessions[:limit]

        if not sessions:
            print(f"\nNo sessions found for {provider.display_name}")
            continue

        print(f"\n{provider.display_name} Sessions ({len(sessions)} found):")
        print("=" * 60)

        for i, session_path in enumerate(sessions, 1):
            try:
                conv = provider.parse_conversation(session_path, detailed=False)
                modified = datetime.fromtimestamp(session_path.stat().st_mtime)
                size_kb = session_path.stat().st_size / 1024
                preview = conv.first_user_message or "No preview"

                print(f"\n{i}. {conv.project_name or 'Unknown project'}")
                print(f"   ID: {conv.id[:16]}...")
                print(f"   Modified: {modified.strftime('%Y-%m-%d %H:%M')}")
                print(f"   Messages: {conv.message_count}")
                print(f"   Size: {size_kb:.1f} KB")
                print(f"   Preview: \"{preview[:60]}...\"")
            except Exception as e:
                print(f"\n{i}. Error reading: {session_path.name}")
                print(f"   Error: {e}")

    print()


def extract_sessions(
    provider_name: str,
    indices: List[int],
    output_dir: Path,
    format: str = "markdown",
    detailed: bool = False,
):
    """Extract specific sessions by index."""
    providers = [p for p in get_available_providers() if p.name == provider_name]
    if not providers:
        print(f"Provider '{provider_name}' not found or has no data.")
        return

    provider = providers[0]
    sessions = provider.find_sessions()
    exporter = get_exporter(format)

    success = 0
    for idx in indices:
        if 0 <= idx < len(sessions):
            session_path = sessions[idx]
            try:
                conv = provider.parse_conversation(session_path, detailed=detailed)
                output_path = exporter.save(conv, output_dir)
                print(f"Exported: {output_path.name} ({conv.message_count} messages)")
                success += 1
            except Exception as e:
                print(f"Error extracting session {idx + 1}: {e}")
        else:
            print(f"Invalid session number: {idx + 1}")

    print(f"\nSuccessfully extracted {success}/{len(indices)} sessions to {output_dir}")


def extract_all(
    provider_name: Optional[str] = None,
    output_dir: Optional[Path] = None,
    format: str = "markdown",
    detailed: bool = False,
    limit: Optional[int] = None,
):
    """Extract all sessions from specified or all providers."""
    if output_dir is None:
        output_dir = Path.home() / "Desktop" / "AI Chat Logs"

    providers = get_available_providers()
    if provider_name:
        providers = [p for p in providers if p.name == provider_name]

    exporter = get_exporter(format)
    total_success = 0
    total_count = 0

    for provider in providers:
        sessions = provider.find_sessions()
        if limit:
            sessions = sessions[:limit]

        print(f"\nExtracting {len(sessions)} sessions from {provider.display_name}...")

        for session_path in sessions:
            total_count += 1
            try:
                conv = provider.parse_conversation(session_path, detailed=detailed)
                output_path = exporter.save(conv, output_dir)
                print(f"  Exported: {output_path.name}")
                total_success += 1
            except Exception as e:
                print(f"  Error: {session_path.name} - {e}")

    print(f"\nTotal: {total_success}/{total_count} sessions exported to {output_dir}")


def main():
    parser = argparse.ArgumentParser(
        description="AI Chat Extractor - Extract conversations from AI CLI tools",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --list-providers           # Show available AI tools
  %(prog)s --list                     # List all sessions
  %(prog)s --list --provider codex    # List Codex sessions only
  %(prog)s --extract 1,2,3            # Extract specific sessions
  %(prog)s --all                      # Extract all sessions
  %(prog)s --format json --all        # Export as JSON
  %(prog)s --detailed --extract 1     # Include tool use details
        """,
    )

    parser.add_argument(
        "--list-providers",
        action="store_true",
        help="List all available AI chat providers",
    )
    parser.add_argument(
        "--list", "-l",
        action="store_true",
        help="List available sessions",
    )
    parser.add_argument(
        "--provider", "-p",
        type=str,
        choices=["claude_code", "codex", "gemini_cli", "antigravity"],
        help="Specify provider (default: all available)",
    )
    parser.add_argument(
        "--extract", "-e",
        type=str,
        help="Extract specific sessions by number (comma-separated)",
    )
    parser.add_argument(
        "--all", "-a",
        action="store_true",
        help="Extract all sessions",
    )
    parser.add_argument(
        "--recent", "-r",
        type=int,
        help="Extract N most recent sessions",
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        help="Output directory",
    )
    parser.add_argument(
        "--format", "-f",
        type=str,
        choices=["markdown", "json", "html"],
        default="markdown",
        help="Export format (default: markdown)",
    )
    parser.add_argument(
        "--detailed", "-d",
        action="store_true",
        help="Include tool use, reasoning, and system messages",
    )
    parser.add_argument(
        "--limit",
        type=int,
        help="Limit number of sessions to list/extract",
    )

    args = parser.parse_args()

    # Determine output directory
    output_dir = Path(args.output) if args.output else Path.home() / "Desktop" / "AI Chat Logs"

    if args.list_providers:
        list_providers()
    elif args.list:
        list_sessions(args.provider, args.limit)
    elif args.extract:
        if not args.provider:
            print("Please specify a provider with --provider")
            sys.exit(1)
        indices = [int(x.strip()) - 1 for x in args.extract.split(",")]
        extract_sessions(args.provider, indices, output_dir, args.format, args.detailed)
    elif args.all or args.recent:
        limit = args.recent if args.recent else args.limit
        extract_all(args.provider, output_dir, args.format, args.detailed, limit)
    else:
        # Default: list providers and sessions
        list_providers()
        print("\nUse --list to see available sessions, or --help for more options.")


if __name__ == "__main__":
    main()
