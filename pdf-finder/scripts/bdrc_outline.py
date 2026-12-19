"""Match work titles within a specific BDRC edition's published outline."""

import argparse
from functools import cache
import json
from pathlib import Path
import re
import sys
import unicodedata
from urllib.request import Request, urlopen

from bdrc_pages import bdrc_id


LDS = "https://purl.bdrc.io"
MAX_GRAPH_BYTES = 32 * 1024 * 1024
EWTS_WHEEL = Path(__file__).resolve().parent.parent / "assets" / "ewts" / "pyewts-1.0.0-py3-none-any.whl"


def graph_nodes(url, local_file):
    if local_file:
        with local_file.open("rb") as stream:
            data = stream.read(MAX_GRAPH_BYTES + 1)
    else:
        req = Request(url, headers={
            "User-Agent": "dharma-finder/1.0",
            "Accept": "application/ld+json",
        })
        with urlopen(req, timeout=30) as stream:
            data = stream.read(MAX_GRAPH_BYTES + 1)
    if len(data) > MAX_GRAPH_BYTES:
        raise ValueError("Outline too large. Search by title in BUDA. / 目录文件太大，请在 BUDA 阅览器内按题名查找")
    document = json.loads(data)
    entries = document.get("@graph") if isinstance(document, dict) else None
    if not isinstance(entries, list):
        raise ValueError(f"Missing BDRC outline data / 来源未返回 BDRC 目录数据：{url}")
    return {node["@id"]: node for node in entries if isinstance(node, dict) and "@id" in node}


def values(node, key):
    value = node.get(key)
    return value if isinstance(value, list) else ([] if value is None else [value])


def references(node, key):
    return [value["@id"] for value in values(node, key)
            if isinstance(value, dict) and isinstance(value.get("@id"), str)]


def labels(node, key):
    return [
        {"text": value if isinstance(value, str) else value["@value"],
         "language": value.get("@language") if isinstance(value, dict) else None}
        for value in values(node, key)
        if isinstance(value, str) or isinstance(value, dict) and isinstance(value.get("@value"), str)
    ]


def number(node, key):
    nums = set()
    for value in values(node, key):
        raw = value.get("@value") if isinstance(value, dict) else value
        if re.fullmatch(r"[1-9][0-9]*", str(raw)):
            nums.add(int(raw))
        else:
            return None
    return next(iter(nums)) if len(nums) == 1 else None


@cache
def ewts_converter():
    if not EWTS_WHEEL.is_file():
        raise ValueError("Bundled Tibetan transliteration library missing / 缺少随 Skill 安装的藏文转写库")
    sys.path.insert(0, str(EWTS_WHEEL))
    from pyewts import pyewts

    return pyewts()


def normalize(title):
    text = unicodedata.normalize("NFKC", title)
    if any("\u0f40" <= char <= "\u0f6c" for char in text):
        text = ewts_converter().toWylie(text)
    text = text.casefold().replace("’", "'").replace("‘", "'").replace("ʼ", "'")
    # Preserve syllable boundaries, a-chung and stack markers in romanized titles.
    text = "".join(
        char if unicodedata.category(char)[0] in "LMN" or char in "'+" else " "
        for char in text
    )
    return " ".join(text.split())


def location_info(location, part, edition, max_volume):
    scan_ids = references(location, "contentLocationInstance")
    scan = scan_ids[0] if len(scan_ids) == 1 else None
    volume = number(location, "contentLocationVolume")
    last_volume = number(location, "contentLocationEndVolume")
    start = number(location, "contentLocationPage")
    end = number(location, "contentLocationEndPage")
    data = {
        "scan_instance": scan,
        "start_volume": volume,
        "end_volume": last_volume,
        "start_scan": start,
        "end_scan": end,
    }
    if not scan or not re.fullmatch(r"bdr:W[A-Za-z0-9_-]+", scan) or not all((volume, start, end)):
        data["status"] = "incomplete"
    elif last_volume is None and values(location, "contentLocationEndVolume"):
        data["status"] = "conflicting_coordinates"
    elif ((max_volume is not None and max(volume, last_volume or volume) > max_volume)
          or (last_volume is not None and last_volume < volume)
          or ((last_volume is None or last_volume == volume) and end < start)):
        data["status"] = "conflicting_coordinates"
    elif last_volume is not None and last_volume > volume:
        data["status"] = "multi_volume"
    else:
        data["status"] = "single_volume_catalogued"
        data["bdrc_pages_args"] = [
            part, "--version", edition, "--scan", scan, "--volume", str(volume),
            "--expect", f"{start}-{end}",
        ]
    return data


def matches_in_outline(nodes, edition, query, max_volume):
    candidates = []
    edition_ref = f"bdr:{edition}"
    for part, node in nodes.items():
        if references(node, "inRootInstance") != [edition_ref]:
            continue
        title_labels = labels(node, "skos:prefLabel")
        for title in references(node, "hasTitle"):
            for label in labels(nodes.get(title, {}), "rdfs:label"):
                if label not in title_labels:
                    title_labels.append(label)
        matching = [label for label in title_labels if query in normalize(label["text"])]
        if not matching:
            continue
        exact = any(query == normalize(label["text"]) for label in matching)
        candidates.append({
            "part": part,
            "work": references(node, "instanceOf"),
            "kind": references(node, "partType"),
            "match": "exact" if exact else "contains",
            "titles": title_labels,
            "colophon": labels(node, "colophon"),
            "location_statement": labels(node, "contentLocationStatement"),
            "locations": [
                location_info(nodes[ref], part, edition, max_volume)
                for ref in references(node, "contentLocation") if ref in nodes
            ],
            "record_url": f"{LDS}/resource/{part.removeprefix('bdr:')}.jsonld",
        })
    return sorted(candidates, key=lambda item: (item["match"] != "exact", item["part"]))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__ + " 按题名查指定版本的 BDRC 分篇目录。")
    parser.add_argument("edition", type=bdrc_id, help="BDRC edition instance ID, usually MW… / 版本号，通常以 MW 开头")
    parser.add_argument("title", help="catalogued title, in Tibetan script or Wylie where available / 目录题名，尽量用藏文或 Wylie")
    parser.add_argument("--edition-file", type=Path, help="reuse official edition JSON-LD / 复用官方版本 JSON-LD")
    parser.add_argument("--outline-file", type=Path, help="reuse official outline JSON-LD / 复用官方分篇目录 JSON-LD")
    parser.add_argument("--limit", type=int, default=20, help="result limit / 结果上限 (1–100)")
    args = parser.parse_args()
    query = normalize(args.title)
    if not query or not 1 <= args.limit <= 100:
        parser.error("provide a title and a result limit from 1 to 100")
    try:
        edition_ref = f"bdr:{args.edition}"
        edition_url = f"{LDS}/resource/{args.edition}.jsonld"
        edition = graph_nodes(edition_url, args.edition_file).get(edition_ref)
        if edition is None:
            raise ValueError(f"Edition missing from record / 书目数据内没有所请求的版本 {edition_ref}")
        outline_refs = references(edition, "hasOutline")
        if len(outline_refs) != 1 or not re.fullmatch(r"bdr:O[A-Za-z0-9_-]+", outline_refs[0]):
            raise ValueError(f"{edition_ref} has no unique outline. Check BUDA. / 暂无唯一的分篇目录，请转到 BUDA 查阅")
        outline_url = f"{LDS}/graph/{outline_refs[0].removeprefix('bdr:')}.jsonld"
        outline = graph_nodes(outline_url, args.outline_file)
        if outline_refs[0] not in outline or edition_ref not in outline:
            raise ValueError("Outline or edition ID differs from the catalog record / 分篇目录的目录号或版本号与书目记录不一致")
        results = matches_in_outline(outline, args.edition, query, number(edition, "numberOfVolumes"))
        print(json.dumps({
            "edition": edition_ref, "edition_url": edition_url, "outline_url": outline_url,
            "match_count": len(results), "matches": results[:args.limit],
        }, ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError, TypeError) as error:
        sys.exit(f"BDRC outline search failed / BDRC 分篇搜索失败：{error}")


if __name__ == "__main__":
    main()
