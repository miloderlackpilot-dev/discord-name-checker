"""Small ANSI/ASCII Crimson Eye inspired terminal intro. No dependencies."""
RED = "\033[91m"
DARK_RED = "\033[31m"
RESET = "\033[0m"
BOLD = "\033[1m"

def show_banner():
    print(RED + BOLD + r"""
             .-""""-.
          .-'  .--.  '-.
        .'   .'    '.   '.
       /    /  .--.      \
      ;    |  (    )  |    ;
      |    |   '--'   |    |
      ;     \        /     ;
       \     '.____.'     /
        '.              .'
          '-.________.-'
""" + RESET)
    print(DARK_RED + BOLD + r"""
 ____   ____ ____  
|  _ \ / ___/ ___| 
| | | | |   \___ \ 
| |_| | |___ ___) |
|____/ \____|____/ 
""" + RESET)
    print("  DISCORD COMBINATION CHECKER")
    print("  " + "-" * 31)
    print("  Offline candidate generator | iSH ready")
