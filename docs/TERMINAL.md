# The terminal

![SUDOSOC Terminal](screenshots/terminal.jpg)

Konsole's engine in a window of our own, so whatever runs in Konsole runs here.
What is around it is ours: tabs, splits, a status bar that knows the state of the
system, a prompt that reports to it, and one column that changes all of it.

Open it from the dock, with `Ctrl+Alt+T`, or with `Meta+Enter` for the one that
comes down from the top of the screen and goes back up with the same keys.

## The status bar

| | | Click it |
|---|---|---|
| LOCKED / LAB | The mode the system is in. The edge of the bar has its colour | The other half switches, and asks for your password. Right-click LAB to give it an end: one, two or four hours, then it locks itself |
| Shield | The scope | Set it |
| Branch | Of the git repository you are in; `*` means changes not committed | `git status` |
| Folder | Where you are | Opens it in the file manager |
| Slashes | The last 14 commands. Tall took long, red failed | Choose one to put it on the line again |
| Tick or cross | How the last command went and how long it took; while one runs, its name and the time so far | |
| Address | Yours, or the VPN's when there is one, in green | Copies it |
| Clock | Kernel, and processor and memory, can be added | |

In a narrow window the less important ones step aside.

## The scope

The targets you have permission for:

```
sudosoc scope set 10.10.14.0/24 example.com
sudosoc scope add 10.10.20.5
sudosoc scope off
```

While one is set, `nmap`, `sqlmap`, `ffuf`, `hydra` and some thirty others do not
start when the command names anything else:

```
❯ nmap -sV 8.8.8.8
Outside the scope: 8.8.8.8
nmap was not started. In scope: 10.10.14.0/24, example.com
```

It catches the typing mistake. It reads the line you typed, so it does not see a
target inside a script, a configuration file or Metasploit's own console, and
`command nmap ...` goes past it once. It is not a firewall.

## The journal

`Ctrl+Shift+P`, then "Start the journal". From then on every command is written
down with its time, folder, result and duration, one file a day in
`~/.local/share/sudosoc/journal`, tab-separated so a spreadsheet opens it. The bar
says JOURNAL while it is on. Commands that start with a space are left out. A
password typed as part of a command is not: the files are readable only by you.

## Making it yours

`Ctrl+,` opens the column; Settings > Appearance > Terminal has the same one. Changes
show at once, in every open terminal.

- **Colours**: as the system, any SUDOSOC theme, or five that are for the terminal
  alone: Crimson, Midnight, Phosphor, Amber CRT, Arctic light. Any accent.
- **Prompt**: Slash, Blocks, Angled, Minimal, Classic.
- Font, size, line spacing, cursor, margin, opacity, blur, scan lines, what the
  status bar shows, whether tabs come back next time.
- **Save as a file** keeps a look to share or move to another machine. Saved with
  the ending `.colorscheme` it is one that plain Konsole reads.

From a shell:

```
sudosoc-terminal get
sudosoc-terminal set prompt=blocks scheme=phosphor size=12
sudosoc-terminal set reset
```

## Keys

| | |
|---|---|
| `Ctrl+Shift+T` / `N` / `W` | new tab, new window, close |
| `Ctrl+Tab`, `Alt+1` to `Alt+9` | between tabs. Drag one to move it, double-click to name it |
| `Ctrl+Shift+R` / `D` | split to the right, downwards |
| `Ctrl+Shift+arrows` | between the splits |
| `Ctrl+Shift+F` | find |
| `Ctrl+Shift+P` | commands: everything above, and your saved ones |
| `Ctrl+Shift+C` / `V` / `K` | copy, paste, clear |
| `Ctrl++` / `-` / `0` | text size |
| `F11` | full screen |
| `Ctrl+R`, `Ctrl+T`, `Alt+C` | in the shell: search the history, find a file, go to a folder |

Saved commands are lines of `name = command` in `~/.config/sudosoc/snippets.txt`.
Choosing one types it and waits for you to press Enter.

## The prompt

```
 seif / SUDOSOC ARCH OS / ~/Projects/argus / main* / LAB   12s  failed 2
❯
```

Who you are, the system, where you are, the git branch, LAB while the system is
open, how long the last command took if that was over five seconds, and its code
if it failed. Over SSH the second plate names the machine, and as root the arrow is
a `#`. It works in any terminal; only the status bar needs ours.

The first terminal after logging in shows the mark and the machine. The column has
a switch for it, or put `SUDOSOC_GREETING=0` above the SUDOSOC line in `~/.bashrc`.

With it come a long history shared by all terminals and, for a command that is not
installed, the name of the package that has it.

## Konsole

There is one terminal. The name Konsole, its command and its shortcut open ours,
and the terminal panels inside Dolphin and Kate take the colours, font and prompt
you set here. The original is still at `/usr/bin/konsole`.

## When it does not open

The part between our window and Konsole is compiled on your machine, and again by
pacman when Qt or KDE change. If it is missing, `sudosoc-terminal` opens plain
Konsole. Settings > System > Health says so and builds it again.
