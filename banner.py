"""DCC terminal identity, inspired by the Crimson Eye project."""
RED = "\033[91m"
DIM = "\033[31m"
WHITE = "\033[97m"
RESET = "\033[0m"
BOLD = "\033[1m"


def show_banner():
    eye = [
        "                 .-=================================-.",
        "             .-='                                       '=-.",
        "          .-'             .-----------------.             '-.",
        "        .'              .'                   '.              '.",
        "       /              .'        .------.       '.              \\",
        "      /              /        .'  .--.  '.       \\              \\",
        "     ;              ;        /   /    \\   \\       ;              ;",
        "     |              |       |   |  ()  |   |       |              |",
        "     ;              ;        \\   \\    /   /       ;              ;",
        "      \\              \\        '.  '--'  .'       /              /",
        "       \\              '.         '------'       .'              /",
        "        '.               '.                   .'               .'",
        "          '-.              '-----------------'              .-'",
        "             '-=.                                       .-'",
        "                 '-------------------------------------'",
    ]
    wordmark = [
        "██████╗  ██████╗ ██████╗",
        "██╔══██╗██╔════╝██╔════╝",
        "██║  ██║██║     ██║     ",
        "██║  ██║██║     ██║     ",
        "██████╔╝╚██████╗╚██████╗",
        "╚═════╝  ╚═════╝ ╚═════╝",
    ]
    print(RED + BOLD + "\\n".join(eye) + RESET)
    print(DIM + BOLD + "\\n".join(wordmark) + RESET)
    print(WHITE + BOLD + "  D I S C O R D   C A N D I D A T E   C U R A T O R" + RESET)
    print("  " + DIM + "─" * 53 + RESET)
    print("  LOCAL CANDIDATE ENGINE  |  MANUAL REVIEW  |  iSH")
    print()
