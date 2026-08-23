#!/usr/bin/env python3
"""
Word Flipper — treats digraphs (ch, sh, th, ph, wh, gh, ng, ck, qu) as single
sound units, then applies the following transformation:

  1. Move unit at index 0  →  index n-1
  2. Move unit that was at index n-1  →  index 0
  3. Swap units at index 1 and index 2
  4. Print the result

Flags:
  -r   Reverse mode — given the scrambled word, print the original that
       would have produced it.  (The transform is its own inverse, so the
       same algorithm is applied; only the presentation differs.)

Interactive commands:
  v    Add a vowel substitution pair (e.g. e→o).  All substitutions are
       applied to the flipped result and shown as an "alt" line.
  ch   Add a char combo to resolve to 'ch' (default 'sh').
  stat Show the active filters and vowel substitutions.
  r    Reload the script in-place (useful for testing file changes without exiting).

Loops with a prompt so the user can enter more words or type 'exit' to quit.
"""

import os
import re
import sys

# ── ANSI colour helpers ──────────────────────────────────────────────────────

BOLD      = "\033[1m"
DIM       = "\033[2m"
RESET     = "\033[0m"
CYAN      = "\033[36m"
GREEN     = "\033[32m"
YELLOW    = "\033[33m"
MAGENTA   = "\033[35m"
WHITE     = "\033[97m"
BLUE      = "\033[34m"
RED       = "\033[31m"
GREY      = "\033[90m"

BAR       = f"{GREY}{'═' * 46}{RESET}"
BAR_THIN  = f"{GREY}{'─' * 46}{RESET}"

# ── Config ───────────────────────────────────────────────────────────────────

# Digraphs to treat as single sound units (order matters — longer first)
DIGRAPHS = ["ch", "sh", "th", "ph", "wh", "gh", "ng", "ck", "qu"]

# Consonants that gain an 'h' when at index 0 or n-1 of the flipped tokens
EDGE_H_CONSONANTS = {"c", "s", "p", "t"}

# Vowel substitution map — applied to flipped output to show alternates.
# Keys are replaced by their values (case-insensitive matching, preserves case).
# Default: i → a
VOWEL_SUBS: dict[str, str] = {"i": "a"}

# Char combos that should be replaced with 'ch' in the ch alt.
# Default: sh → ch
CH_SOURCES: set[str] = {"sh"}


# ── Tokeniser ────────────────────────────────────────────────────────────────

def tokenise(word: str) -> list[str]:
    """Split a word into sound units, keeping digraphs together."""
    tokens = []
    i = 0
    lower = word.lower()
    while i < len(word):
        matched = False
        for dg in DIGRAPHS:
            if lower[i : i + len(dg)] == dg:
                tokens.append(word[i : i + len(dg)])
                i += len(dg)
                matched = True
                break
        if not matched:
            tokens.append(word[i])
            i += 1
    return tokens


# ── Flip ─────────────────────────────────────────────────────────────────────

def flip(tokens: list[str]) -> list[str]:
    """
    Perform the flip transformation on a list of sound-unit tokens.

    Steps:
      1. Move token[0]   → end   (index n-1)
      2. Move token[n-1]  → front (index 0)   [using the *original* last token]
      3. Swap tokens at new index 1 & 2

    The transform is an involution (self-inverse): applying it twice returns the
    original sequence.
    """
    if len(tokens) < 2:
        return list(tokens)

    first = tokens[0]
    last = tokens[-1]
    middle = tokens[1:-1]

    result = [last] + middle + [first]

    if len(result) >= 3:
        result[1], result[2] = result[2], result[1]

    return result


def process(word: str) -> tuple[str, list[str]]:
    """Tokenise → flip → return (joined_result, flipped_tokens)."""
    tokens = tokenise(word)
    flipped = flip(tokens)
    return "".join(flipped), flipped


# ── Alt generators ───────────────────────────────────────────────────────────

def apply_vowel_subs(word: str) -> str | None:
    """
    Apply all active vowel substitutions to *word*.

    Returns the altered string, or None if no substitution matched.
    """
    chars = list(word)
    changed = False
    for idx, ch in enumerate(chars):
        low = ch.lower()
        if low in VOWEL_SUBS:
            rep = VOWEL_SUBS[low]
            chars[idx] = rep.upper() if ch.isupper() else rep
            changed = True
    return "".join(chars) if changed else None


def apply_edge_h(tokens: list[str]) -> str | None:
    """
    If the token at index 0 or index n-1 is a single consonant in
    {c, s, p, t}, produce an alt where that consonant gains an 'h'
    (becoming a digraph: ch, sh, ph, th).

    Returns the altered string, or None if no edge consonant matched.
    """
    if not tokens:
        return None

    out = list(tokens)
    changed = False

    for pos in (0, len(out) - 1):
        tok = out[pos]
        if tok.lower() in EDGE_H_CONSONANTS:
            h = "H" if tok.isupper() else "h"
            out[pos] = tok + h
            changed = True

    return "".join(out) if changed else None


def apply_ch_subs(word: str) -> str | None:
    """
    Replace all occurrences of strings in CH_SOURCES with 'ch'.
    Returns the altered string, or None if no substitution matched.
    """
    if not CH_SOURCES:
        return None

    changed = False
    out = word
    for src in CH_SOURCES:
        pattern = re.compile(re.escape(src), re.IGNORECASE)
        def repl(m):
            nonlocal changed
            changed = True
            match_str = m.group(0)
            if match_str.isupper():
                return "CH"
            elif match_str.istitle():
                return "Ch"
            else:
                return "ch"
        
        out = pattern.sub(repl, out)

    return out if changed else None


# ── Pretty printer ───────────────────────────────────────────────────────────

def print_result(word: str, result: str, flipped_tokens: list[str], reverse: bool):
    """Print the flip result inside a styled box with any applicable alts."""
    arrow = "←" if reverse else "→"

    print(BAR)

    # Main result line
    if reverse:
        print(
            f"  {CYAN}{BOLD}{word}{RESET}"
            f"  {DIM}{arrow}{RESET}"
            f"  {GREEN}{BOLD}{result}{RESET}"
            f"  {GREY}({result} would produce {word}){RESET}"
        )
    else:
        print(
            f"  {CYAN}{BOLD}{word}{RESET}"
            f"  {DIM}{arrow}{RESET}"
            f"  {GREEN}{BOLD}{result}{RESET}"
        )

    # ── Alts ──
    alts_printed = False

    # Vowel substitution alt
    vowel_alt = apply_vowel_subs(result)
    if vowel_alt is not None:
        if not alts_printed:
            print(BAR_THIN)
            alts_printed = True
        print(
            f"  {YELLOW}alt{RESET} {DIM}vowel{RESET}  "
            f"  {YELLOW}{BOLD}{vowel_alt}{RESET}"
        )

    # Edge-H digraph alt
    edge_alt = apply_edge_h(flipped_tokens)
    if edge_alt is not None:
        if not alts_printed:
            print(BAR_THIN)
            alts_printed = True
        print(
            f"  {MAGENTA}alt{RESET} {DIM}edge+h{RESET} "
            f"  {MAGENTA}{BOLD}{edge_alt}{RESET}"
        )

    # CH substitution alt
    ch_alt = apply_ch_subs(result)
    if ch_alt is not None:
        if not alts_printed:
            print(BAR_THIN)
            alts_printed = True
        print(
            f"  {CYAN}alt{RESET} {DIM}ch-sub{RESET} "
            f"  {CYAN}{BOLD}{ch_alt}{RESET}"
        )

    print(BAR)


# ── Interactive vowel sub management ─────────────────────────────────────────

def add_vowel_sub():
    """Interactive prompt to add a new vowel substitution pair."""
    vowels = set("aeiouAEIOU")
    try:
        src = input(f"  {YELLOW}vowel to replace:{RESET} ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return
    if len(src) != 1 or src not in vowels:
        print(f"  {RED}'{src}' is not a single vowel{RESET}")
        return
    try:
        dst = input(f"  {YELLOW}replace '{src}' with:{RESET} ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return
    if len(dst) != 1 or dst not in vowels:
        print(f"  {RED}'{dst}' is not a single vowel{RESET}")
        return
    VOWEL_SUBS[src] = dst
    print(f"  {GREEN}added:{RESET} {src} → {dst}  {GREY}(active: {fmt_subs()}){RESET}")


def fmt_subs() -> str:
    """Format the current vowel substitution map for display."""
    return ", ".join(f"{k}→{v}" for k, v in VOWEL_SUBS.items())


def add_ch_sub():
    """Interactive prompt to add a new char combo to resolve to 'ch'."""
    try:
        src = input(f"  {CYAN}combo to replace with 'ch':{RESET} ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return
    if not src:
        return
    CH_SOURCES.add(src)
    print(f"  {GREEN}added:{RESET} {src} → ch  {GREY}(active: {fmt_ch_subs()}){RESET}")


def fmt_ch_subs() -> str:
    """Format the current ch substitution map for display."""
    return ", ".join(f"{s}→ch" for s in sorted(CH_SOURCES))


def print_stats():
    """Print the currently active filters and stats."""
    print(BAR)
    print(f"  {BOLD}Active Filters:{RESET}")
    print(f"    {YELLOW}vowel{RESET}  {GREY}[{fmt_subs()}]{RESET}")
    print(f"    {MAGENTA}edge+h{RESET} {GREY}[c,s,p,t]+h @0|n-1{RESET}")
    print(f"    {CYAN}ch-sub{RESET} {GREY}[{fmt_ch_subs()}]{RESET}")
    print(BAR)


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    args = sys.argv[1:]
    reverse = False

    if args and args[0] == "-r":
        reverse = True
        args = args[1:]

    # If a word was passed as a CLI argument, process it first
    if args:
        word = args[0]
        result, flipped_tokens = process(word)
        print_result(word, result, flipped_tokens, reverse)

    # Interactive loop
    mode = "decode" if reverse else "flip"
    prompt = (
        f"\n{WHITE}{BOLD}» {RESET}"
        f"{DIM}word to {mode}{RESET}"
        f" {GREY}│{RESET}"
        f" {YELLOW}v{RESET}{DIM}owel sub{RESET}"
        f" {GREY}│{RESET}"
        f" {CYAN}ch{RESET}{DIM} sub{RESET}"
        f" {GREY}│{RESET}"
        f" {MAGENTA}stat{RESET}"
        f" {GREY}│{RESET}"
        f" {BLUE}r{RESET}{DIM}eload{RESET}"
        f" {GREY}│{RESET}"
        f" {RED}exit{RESET}"
        f"{WHITE}{BOLD} : {RESET}"
    )

    while True:
        try:
            inp = input(prompt).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not inp or inp.lower() == "exit":
            break
        if inp.lower() == "r":
            print(f"  {BLUE}Reloading app...{RESET}")
            os.execv(sys.executable, [sys.executable] + sys.argv)
        if inp.lower() == "v":
            add_vowel_sub()
            continue
        if inp.lower() == "ch":
            add_ch_sub()
            continue
        if inp.lower() == "stat":
            print_stats()
            continue
        result, flipped_tokens = process(inp)
        print_result(inp, result, flipped_tokens, reverse)


if __name__ == "__main__":
    main()
