from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class AuthoritySource:
    jurisdiction: str
    category: str
    title: str
    url: str
    why_it_matters: str


def default_authority_sources() -> list[AuthoritySource]:
    """Canonical public resources the assistant should cite for non-CCR questions."""
    return [
        AuthoritySource(
            jurisdiction="Riverwalk HOA",
            category="Governing Documents",
            title="Riverwalk CCRs + Bylaws JSON Corpus",
            url="output/riverwalk_ccrs_kb.json",
            why_it_matters="Primary authority for covenant, architectural, and enforcement questions.",
        ),
        AuthoritySource(
            jurisdiction="North Carolina",
            category="State Law",
            title="N.C. Planned Community Act (Chapter 47F)",
            url="https://www.ncleg.gov/Laws/GeneralStatuteSections/Chapter47F",
            why_it_matters="Baseline rights/obligations for HOA governance in planned communities.",
        ),
        AuthoritySource(
            jurisdiction="North Carolina",
            category="State Law",
            title="N.C. Nonprofit Corporation Act (Chapter 55A)",
            url="https://www.ncleg.gov/Laws/GeneralStatuteSections/Chapter55A",
            why_it_matters="Corporate governance rules often referenced by HOA bylaws and board process.",
        ),
        AuthoritySource(
            jurisdiction="City of Raleigh",
            category="Local Ordinances",
            title="Raleigh Code of Ordinances",
            url="https://library.municode.com/nc/raleigh/codes/code_of_ordinances",
            why_it_matters="City-level rules that can affect property use, nuisances, and local compliance.",
        ),
        AuthoritySource(
            jurisdiction="City of Raleigh",
            category="Noise and Nuisance",
            title="City of Raleigh Public Nuisances",
            url="https://raleighnc.gov/housing/services/public-nuisances",
            why_it_matters="Official City guidance for noise complaints and nuisance enforcement, including where residents should report disruptive noise.",
        ),
        AuthoritySource(
            jurisdiction="City of Raleigh",
            category="Noise and Nuisance",
            title="City of Raleigh Amplified Sound",
            url="https://raleighnc.gov/services/amplified-sound",
            why_it_matters="Official City rules for amplified sound at commercial establishments, including time-based limits and complaint channels.",
        ),
        AuthoritySource(
            jurisdiction="City of Raleigh",
            category="Public Services",
            title="City of Raleigh Departments & Services",
            url="https://raleighnc.gov/services",
            why_it_matters="Operational city resources for permits, inspections, utilities, and code services.",
        ),
        AuthoritySource(
            jurisdiction="Wake County",
            category="Public Records",
            title="Wake County Register of Deeds",
            url="https://www.wake.gov/departments-government/register-deeds",
            why_it_matters="Source for recorded declarations, amendments, plats, and property records.",
        ),
        AuthoritySource(
            jurisdiction="Wake County",
            category="Housing & Code",
            title="Wake County Planning, Development & Inspections",
            url="https://www.wake.gov/departments-government/planning-development-inspections",
            why_it_matters="County-side permitting, inspections, and code information.",
        ),
    ]


def write_authority_sources_json(output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = [asdict(source) for source in default_authority_sources()]
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
