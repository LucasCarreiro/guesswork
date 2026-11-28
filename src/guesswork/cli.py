from __future__ import annotations

import os
import random
import sys
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from typing import Annotated, Iterator, NoReturn, Optional

import typer
from rich.align import Align
from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.text import Text

from guesswork import __version__
from guesswork.game import Game, InvalidGuess
from guesswork.render import board, distribution_chart, keyboard, legend, row, stats_table
from guesswork.scoring import score
from guesswork.stats import Stats, StatsError, StatsStore, default_stats_path
from guesswork.words import WordListError, daily_number, daily_word, load_words, pick_word

app = typer.Typer(
    name="guesswork",
    help="Guess the hidden word in a handful of tries, right in your terminal.",
)
console = Console()
error_console = Console(stderr=True)

PRAISE = {1: "Unbelievable", 2: "Brilliant", 3: "Sharp", 4: "Solid", 5: "Nice"}

Force = Annotated[bool, typer.Option("--force", "-f", help="Skip the confirmation prompt.")]
Plain = Annotated[
    bool,
    typer.Option("--plain", help="Mark letters with symbols instead of colors (also on when NO_COLOR is set)."),
]


def fail(message: str) -> NoReturn:
    error_console.print(f"[bold red]Error:[/bold red] {escape(message)}")
    raise typer.Exit(code=1)


@contextmanager
def handle_errors() -> Iterator[None]:
    try:
        yield
    except (WordListError, StatsError) as exc:
        fail(str(exc))


def use_plain(flag: bool) -> bool:
    return flag or bool(os.environ.get("NO_COLOR"))


def heading(game: Game, title: str) -> str:
    if game.won:
        status = f"solved in {len(game.attempts)}"
    elif game.lost:
        status = "out of guesses"
    else:
        status = f"guess {game.turn} of {game.max_attempts}"
    mode = " · hard mode" if game.hard else ""
    return f"[bold]{escape(title)}[/bold] · {status}{mode}"


def draw(game: Game, title: str, plain: bool, message: str | None = None) -> None:
    if console.is_terminal:
        console.clear()
    console.rule(heading(game, title))
    console.print()
    console.print(board(game, plain))
    console.print()
    console.print(keyboard(game.letter_states(), plain))
    console.print()
    console.print(Align.center(legend(plain)))
    if message:
        console.print()
        console.print(Align.center(Text(message, style="bold red")))


def announce(game: Game, share_title: str) -> None:
    console.print()
    if game.won:
        used = len(game.attempts)
        praise = "Close call" if used == game.max_attempts else PRAISE.get(used, "Nice")
        console.print(f"[bold green]✔ {praise}![/bold green] You found [bold]{game.answer}[/bold] in {used}/{game.max_attempts}.")
    else:
        console.print(f"[bold red]✘ Out of guesses.[/bold red] The word was [bold]{game.answer}[/bold].")
    console.print(Panel(game.share_text(share_title), title="Share", expand=False))


def run_game(game: Game, title: str, share_title: str, plain: bool) -> bool:
    message = None
    while not game.over:
        draw(game, title, plain, message)
        try:
            raw = console.input(f"[bold]Guess {game.turn}/{game.max_attempts}[/bold] › ")
            if not sys.stdin.isatty():
                console.print(raw, markup=False, highlight=False)
        except (EOFError, KeyboardInterrupt):
            console.print()
            console.print(f"[yellow]Game abandoned.[/yellow] The word was [bold]{game.answer}[/bold].")
            return False
        try:
            game.guess(raw)
            message = None
        except InvalidGuess as exc:
            message = str(exc)
    draw(game, title, plain)
    announce(game, share_title)
    return True


def summary_line(stats: Stats) -> str:
    return (
        f"[dim]Played {stats.played} · Won {stats.win_rate:.0%} · "
        f"Streak {stats.current_streak} · Best {stats.max_streak}[/dim]"
    )


def show_version(value: bool) -> None:
    if value:
        console.print(f"guesswork {__version__}")
        raise typer.Exit()


@app.command(help="Start a new game.")
def play(
    length: Annotated[int, typer.Option("--length", "-l", min=3, max=12, help="Number of letters in the word.")] = 5,
    attempts: Annotated[int, typer.Option("--attempts", "-a", min=1, max=12, help="How many guesses you get.")] = 6,
    hard: Annotated[bool, typer.Option("--hard", help="Every revealed hint must be used in later guesses.")] = False,
    strict: Annotated[bool, typer.Option("--strict", help="Only accept guesses that are in the word list.")] = False,
    daily: Annotated[bool, typer.Option("--daily", "-d", help="Play today's puzzle (the same word all day).")] = False,
    seed: Annotated[Optional[int], typer.Option("--seed", help="Pick the word with a fixed random seed.")] = None,
    words: Annotated[
        Optional[Path],
        typer.Option("--words", "-w", help="Use your own word list (any text file, one or more words per line)."),
    ] = None,
    plain: Plain = False,
    no_stats: Annotated[bool, typer.Option("--no-stats", help="Practice without recording statistics.")] = False,
) -> None:
    if daily and seed is not None:
        fail("--daily and --seed cannot be used together.")
    plain = use_plain(plain)
    with handle_errors():
        word_list = load_words(length, words)
    store = None if no_stats else StatsStore(default_stats_path())
    stats = Stats()
    if store is not None:
        with handle_errors():
            stats = store.load()
    today = date.today()
    if daily:
        if store is not None and stats.played_daily(length, today):
            console.print(
                "You already played today's puzzle. Come back tomorrow, "
                "or start a random game with [bold]guesswork play[/bold]."
            )
            raise typer.Exit()
        answer = daily_word(word_list, today)
        title = f"guesswork daily #{daily_number(today)}"
        share_title = f"guesswork #{daily_number(today)}"
    else:
        answer = pick_word(word_list, random.Random(seed))
        title = share_title = "guesswork"
    game = Game(answer, attempts, hard=hard, dictionary=word_list if strict else None)
    finished = run_game(game, title, share_title, plain)
    if store is None or not (finished or game.attempts):
        return
    stats.record(game.won, len(game.attempts))
    if daily:
        stats.mark_daily(length, today)
    with handle_errors():
        store.save(stats)
    console.print(summary_line(stats))


@app.command("stats", help="Show your win rate, streaks and guess distribution.")
def show_stats(
    reset: Annotated[bool, typer.Option("--reset", help="Start your statistics from zero.")] = False,
    force: Force = False,
) -> None:
    store = StatsStore(default_stats_path())
    if reset:
        if not force and not typer.confirm("Reset all statistics?", default=False):
            console.print("Canceled.")
            raise typer.Exit()
        with handle_errors():
            store.save(Stats())
        console.print("[green]✔[/green] Statistics reset.")
        return
    with handle_errors():
        stats = store.load()
    if stats.played == 0:
        console.print("No games yet. Start one with [bold]guesswork play[/bold].")
        return
    console.print(stats_table(stats))
    console.print("[bold]Guess distribution[/bold]")
    console.print(distribution_chart(stats))


@app.command(help="Explain how to play.")
def rules(plain: Plain = False) -> None:
    plain = use_plain(plain)
    answer, guess = "PLANT", "CLASP"
    console.rule("[bold]How to play[/bold]")
    console.print("Find the hidden word. After each guess, every letter is marked:")
    console.print()
    console.print(Align.center(row(guess, score(guess, answer), plain)))
    console.print()
    console.print(Align.center(legend(plain)))
    console.print()
    paragraphs = (
        f"Here the hidden word is {answer}: L and A are in the right spot, P is in the word "
        "but somewhere else, and C and S are not in it at all.",
        "A letter is only marked as many times as it appears in the hidden word, so guessing "
        "a letter twice can earn one hint and one miss.",
        "Hard mode (--hard) makes you reuse every hint you have found. "
        "Press Ctrl+C or Ctrl+D at the prompt to give up and see the word.",
    )
    for paragraph in paragraphs:
        console.print(paragraph)
        console.print()


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    version: Annotated[
        Optional[bool],
        typer.Option(
            "--version",
            "-V",
            help="Show the version and exit.",
            callback=show_version,
            is_eager=True,
        ),
    ] = None,
) -> None:
    if ctx.invoked_subcommand is None:
        ctx.invoke(play)
