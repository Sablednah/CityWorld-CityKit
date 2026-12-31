#!/usr/bin/env python3
"""Keeps the mod's language files in step with assets/cityworld_citykit/lang/en_us.json.

en_us.json is written by gen_kit.py; the other languages are translated by hand. The game falls back to English,
not to a sister language, so a language's other countries are given copies of its file (de_ch without its sharp s).

    scripts/gen_lang.py            write the regional copies, and check
    scripts/gen_lang.py --check    write nothing; check

Either way it exits 1 with a list when a language has missing or extra keys, another number of %s places, a lost
line break, or a regional copy that is out of date.

gen_kit.py keeps what is here when it writes the assets anew: run this after it, for the texts that are new.
"""
import json, re, sys
from pathlib import Path

LANG = Path(__file__).resolve().parent.parent / "src/main/resources/assets/cityworld_citykit/lang"
VARIANTS = {
    "es_es": ["es_mx", "es_ar", "es_cl", "es_ec", "es_uy", "es_ve"],
    "de_de": ["de_at", "de_ch"],
    "fr_fr": ["fr_ca"],
    "pt_br": ["pt_pt"],
}
LANGUAGES = ["zh_cn", *VARIANTS, "en_pt", "enws", "lol_us"]


def read(name):
    return json.loads((LANG / (name + ".json")).read_text(encoding="utf-8"))


def copy_text(name, source):
    text = (LANG / (source + ".json")).read_text(encoding="utf-8")
    return text.replace("ß", "ss") if name == "de_ch" else text


def places(text):
    """The places the game fills, as the argument each takes: "%s %s" and "%1$s %2$s" are both [1, 2]."""
    bare = text.replace("%%", "")
    numbered = [int(n) for n in re.findall(r"%(\d+)\$s", bare)]
    plain = bare.count("%s")
    stray = bare.count("%") - plain - len(numbered)
    if stray or (plain and numbered):
        return None
    return sorted(set(numbered)) if numbered else list(range(1, plain + 1))


def main():
    check = "--check" in sys.argv
    english = read("en_us")
    wrong = []
    for name in LANGUAGES:
        if not (LANG / (name + ".json")).exists():
            wrong.append("%s.json: no such file" % name)
            continue
        theirs = read(name)
        wrong += ["%s: missing %s" % (name, k) for k in english if k not in theirs]
        wrong += ["%s: extra %s" % (name, k) for k in theirs if k not in english]
        for k, v in english.items():
            if k not in theirs:
                continue
            if places(theirs[k]) != places(v):
                wrong.append("%s: %%s places differ in %s: %r" % (name, k, theirs[k]))
            if theirs[k].count("\n") != v.count("\n"):
                wrong.append("%s: line breaks differ in %s" % (name, k))
    for source, others in VARIANTS.items():
        if not (LANG / (source + ".json")).exists():
            continue
        for name in others:
            copy, want = LANG / (name + ".json"), copy_text(name, source)
            if not check:
                copy.write_text(want, encoding="utf-8")
            elif not copy.exists() or copy.read_text(encoding="utf-8") != want:
                wrong.append("%s.json: not the copy of %s.json it should be: run scripts/gen_lang.py" % (name, source))
    for line in wrong:
        print(line)
    print("%d texts, %d languages, %d copies: %s" % (len(english), len(LANGUAGES), sum(map(len, VARIANTS.values())),
                                                     "%d faults" % len(wrong) if wrong else "OK"))
    sys.exit(1 if wrong else 0)


if __name__ == "__main__":
    main()
