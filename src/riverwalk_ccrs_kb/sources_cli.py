from __future__ import annotations

from pathlib import Path

from .authority_sources import write_authority_sources_json


def main() -> None:
    output_path = Path("output/authority_sources.json")
    write_authority_sources_json(output_path)
    print(f"[CLI] Wrote authority source registry to {output_path}")


if __name__ == "__main__":
    main()
