import argparse
import os
from pathlib import Path
from urllib.parse import quote, urlparse

import requests


REQUEST_TIMEOUT = 30


def get_domain(url):
    """Get a hostname from a URL or domain."""
    if not isinstance(url, str) or not url.strip():
        return None

    value = url.strip()
    if value.startswith("http:/") and not value.startswith("http://"):
        value = value.replace("http:/", "http://", 1)
    elif value.startswith("https:/") and not value.startswith("https://"):
        value = value.replace("https:/", "https://", 1)

    parsed = urlparse(value)
    if not parsed.hostname:
        parsed = urlparse(f"//{value}")

    if not parsed.hostname:
        return None

    return parsed.hostname.lower().removeprefix("www.")


def domain_to_name(domain):
    """Build a readable fallback name from a hostname."""
    label = domain.split(".")[0]
    return label.replace("-", " ").replace("_", " ").strip()


def parse_lookup(raw_value, input_type):
    """Turn user input into a lookup, mode, and optional fallback name."""
    value = raw_value.strip()
    if not value:
        return None

    if "|" in value and input_type != "name":
        possible_domain, explicit_name = (part.strip() for part in value.split("|", 1))
        domain = get_domain(possible_domain)
        if domain:
            return (
                domain,
                False,
                explicit_name or domain_to_name(domain),
            )

    if input_type == "name":
        return (value, True, None)

    domain = get_domain(value)
    looks_like_domain = bool(
        domain
        and (
            "://" in value
            or "." in domain
            or "/" in value
        )
    )

    if input_type == "domain":
        if not domain:
            raise ValueError(f"Invalid domain or URL: {value}")
        return (domain, False, domain_to_name(domain))

    if input_type == "auto" and looks_like_domain:
        return (domain, False, domain_to_name(domain))

    return (value, True, None)


def read_input_file(input_file):
    """Read non-empty and non-comment lines from an input file."""
    queries = []
    with input_file.open("r", encoding="utf-8-sig") as file:
        for line in file:
            value = line.strip()
            if value and not value.startswith("#"):
                queries.append(value)
    return queries


def request_logo(session, lookup, token, size=None, fmt=None, by_name=False):
    """Request a logo using a domain or brand name."""
    if by_name:
        url = f"https://img.logo.dev/name/{quote(lookup, safe='')}"
    else:
        url = f"https://img.logo.dev/{lookup}"

    params = {"token": token}

    # a 404 lets us retry missing domains through the name endpoint
    if not by_name:
        params["fallback"] = "404"

    if size:
        params["size"] = size
    if fmt:
        params["format"] = fmt

    response = session.get(
        url,
        params=params,
        stream=True,
        timeout=REQUEST_TIMEOUT,
    )
    try:
        response.raise_for_status()
    except requests.RequestException:
        response.close()
        raise
    return response


def safe_filename(value):
    """Replace characters that are not valid in Windows file names."""
    invalid_chars = '<>:"/\\|?*'
    cleaned = "".join(
        "_" if character in invalid_chars or ord(character) < 32 else character
        for character in value
    )
    return cleaned.strip(" .") or "logo"


def download_logo(
    session,
    lookup,
    by_name,
    fallback_name,
    token,
    output_dir,
    size=None,
    fmt=None,
):
    """Download a logo and retry missing domains by name."""
    try:
        response = request_logo(
            session,
            lookup,
            token,
            size,
            fmt,
            by_name=by_name,
        )
    except requests.HTTPError as error:
        can_retry_by_name = (
            not by_name
            and error.response is not None
            and error.response.status_code == 404
            and fallback_name
        )
        if not can_retry_by_name:
            print(f"Failed to download {lookup}: {error}")
            return

        print(f"No domain logo for {lookup}, retrying by name: {fallback_name}")

        try:
            response = request_logo(
                session,
                fallback_name,
                token,
                size,
                fmt,
                by_name=True,
            )
        except requests.RequestException as name_error:
            print(
                f"Failed to download {lookup} using name "
                f"{fallback_name}: {name_error}"
            )
            return
    except requests.RequestException as error:
        print(f"Failed to download {lookup}: {error}")
        return

    try:
        os.makedirs(output_dir, exist_ok=True)

        content_type = response.headers.get("content-type", "")
        extension = ".png"
        if "jpeg" in content_type:
            extension = ".jpg"
        elif "webp" in content_type:
            extension = ".webp"
        elif "svg" in content_type:
            extension = ".svg"

        file_path = Path(output_dir) / f"{safe_filename(lookup)}{extension}"

        with file_path.open("wb") as file:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    file.write(chunk)

        print(f"Successfully downloaded: {lookup} -> {file_path}")

    except OSError as error:
        print(f"Could not save logo for {lookup}: {error}")
    finally:
        response.close()


def main():
    parser = argparse.ArgumentParser(
        description="Download logos from logo.dev by domain, URL, or brand name",
        epilog=(
            "Examples:\n"
            "  python scraper.py --token KEY logo.dev 'OpenAI'\n"
            "  python scraper.py --token KEY --input-file options.txt "
            "--format png --size 256\n\n"
            "Input file lines can contain a domain, URL, brand name, or:\n"
            "  example.com | Explicit fallback name"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "queries",
        nargs="*",
        metavar="QUERY",
        help="Domains, URLs, or brand names to look up",
    )
    parser.add_argument(
        "-t",
        "--token",
        required=True,
        help="Your logo.dev publishable key",
    )
    parser.add_argument(
        "-i",
        "--input-file",
        dest="input_files",
        action="append",
        default=[],
        type=Path,
        help="Text file with one lookup per line; can be used more than once",
    )
    parser.add_argument(
        "--input-type",
        choices=["auto", "domain", "name"],
        default="auto",
        help="How to interpret inputs (default: auto)",
    )
    parser.add_argument(
        "-o",
        "--output",
        default="logos",
        help="Output directory (default: 'logos')",
    )
    parser.add_argument(
        "--size",
        type=int,
        help="Logo size in pixels (default from logo.dev: 128)",
    )
    parser.add_argument(
        "--format",
        choices=["jpg", "png", "webp"],
        help="Output format (default from logo.dev: jpg)",
    )
    args = parser.parse_args()

    raw_queries = list(args.queries)
    for input_file in args.input_files:
        try:
            raw_queries.extend(read_input_file(input_file))
        except OSError as error:
            parser.error(f"Could not read {input_file}: {error}")

    if not raw_queries:
        parser.error("Provide at least one QUERY or --input-file")

    lookups = []
    seen = set()
    for raw_query in raw_queries:
        try:
            parsed = parse_lookup(raw_query, args.input_type)
        except ValueError as error:
            parser.error(str(error))

        if parsed is None:
            continue

        lookup, by_name, fallback_name = parsed
        key = (by_name, lookup.casefold())
        if key in seen:
            continue

        seen.add(key)
        lookups.append(parsed)

    if not lookups:
        parser.error("No usable lookups were found")

    print(f"Found {len(lookups)} unique logo lookups")
    with requests.Session() as session:
        for lookup, by_name, fallback_name in lookups:
            download_logo(
                session,
                lookup,
                by_name,
                fallback_name,
                args.token,
                args.output,
                args.size,
                args.format,
            )


if __name__ == "__main__":
    main()
