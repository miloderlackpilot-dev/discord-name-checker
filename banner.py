"""Small ANSI/ASCII Crimson Eye inspired terminal intro. No dependencies."""
RED = "\033[91m"
DARK_RED = "\033[31m"
RESET = "\033[0m"
BOLD = "\033[1m"


def show_banner():
    eye = r'''
             .-""""-.
          .-'  .--.  '-.
        .'   .'    '.   '.
       /    /  .--.      \\
      ;    |  (    )  |    ;
      |    |   '--'   |    |
      ;     \\        /     ;
       \\     '.____.'     /
        '.              .'
          '-.________.-'
'''
    logo = r'''
 ____   ____ ____  
|  _ \\ / ___/ ___| 
| | | | |   \\___ \\ 
| |_| | |___ ___) |
|____/ \\____|____/ 
'''
    print(RED + BOLD + eye + RESET)
    print(DARK_RED + BOLD + logo + RESET)
    print("  DISCORD COMBINATION CHECKER")
    print("  " + "-" * 31)
    print("  Offline candidate generator | iSH ready")
