# Logo Scraper

A small batch downloader for the [Logo.dev](https://www.logo.dev/) image API.
It accepts domains, URLs, and brand names directly from the command line or
from one or more text files.

## Requirements

- Python 3.9 or newer
- A Logo.dev publishable key

Install the Python dependency:

~~~powershell
pip install -r requirements.txt
~~~

## Direct lookups

Pass any number of domains, URLs, or brand names after the options:

~~~powershell
python scraper.py --token YOUR_PUBLISHABLE_KEY logo.dev "OpenAI" https://github.com
~~~

In automatic mode:

- domains and URLs use Logo.dev's domain lookup
- other values use Logo.dev's brand-name lookup
- duplicate lookups are skipped

## Text file input

Create a text file such as **options.txt** with one lookup per line:

~~~text
# blank lines and comments are ignored
logo.dev
https://github.com
OpenAI
example.com | Example Company
~~~

Then run:

~~~powershell
python scraper.py --token YOUR_PUBLISHABLE_KEY --input-file options.txt
~~~

**--input-file** can be supplied more than once. File inputs and direct lookups
can also be used together.

The optional **domain | Brand Name** form supplies an explicit name to use if a
domain lookup returns **404 Not Found**.

## Domain fallback

Domain requests use **fallback=404** so a missing domain logo can be detected.
When that happens, the script retries through Logo.dev's name endpoint.

If no explicit fallback name was supplied, the script derives one from the
first part of the domain. For example, **example-company.com** becomes
**example company**.

Direct brand-name inputs go straight to:

~~~text
https://img.logo.dev/name/<brand-name>
~~~

## Input modes

The default **--input-type auto** detects domains, URLs, and names. It can be
overridden when every input should be handled the same way:

~~~powershell
python scraper.py --token YOUR_KEY --input-type domain example.com example.org
python scraper.py --token YOUR_KEY --input-type name "Royal Mail" "Australia Post"
~~~

## Image options

Set the output size:

~~~powershell
python scraper.py --token YOUR_KEY --size 256 logo.dev
~~~

Logo.dev defaults to 128 pixels when **--size** is omitted.

Choose an output format:

~~~powershell
python scraper.py --token YOUR_KEY --format png logo.dev
~~~

Supported values are **jpg**, **png**, and **webp**. PNG supports transparency
when the source logo has a transparent background. It does not remove an
existing solid background.

## Output directory

Logos are saved in **logos** by default. Use **--output** to change it:

~~~powershell
python scraper.py --token YOUR_KEY --output downloaded-logos logo.dev
~~~

The saved extension is selected from the response content type. Characters
that are invalid in Windows file names are replaced with underscores.

## Command reference

~~~powershell
python scraper.py --help
~~~

## Educational use and responsibility

This project is provided for educational and personal experimentation only. It
is not affiliated with or endorsed by Logo.dev.

Using this script does not grant ownership of or additional rights to any logo,
trademark, or other downloaded asset. Users are responsible for complying with
Logo.dev's terms, API policies, rate limits, plan restrictions, and any
applicable copyright, trademark, and licensing requirements.

Do not use this project to bypass access controls, quotas, billing, attribution,
or licensing restrictions. Do not redistribute or commercially use downloaded
assets unless you have the rights and permissions required to do so.
