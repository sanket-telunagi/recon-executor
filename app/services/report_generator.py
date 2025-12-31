import itertools
from rich.console import Console
from rich.table import Table
from rich.style import Style
from typing import List, Dict, Any, Union

def generate_report_excel (result) :
    pass

def generate_report_csv (result) :
    pass



def generate_report_console(data: Union[Dict[str, Any], List[Dict[str, Any]]], title: str = "Data"):

    """
    Displays a dictionary or list of dictionaries as a beautiful, pastel-colored
    table in the terminal using the 'rich' library.

    Args:
        data: A single dictionary or a list of dictionaries.
        title: The title to be displayed above the table.
    """
    if not data:
        print("The dictionary or list is empty. Nothing to display.")
        return

    # A curated list of beautiful pastel hex colors
    PASTEL_COLORS = ["#FFADAD", "#FFD6A5", "#FDFFB6", "#CAFFBF", "#9BF6FF", "#A0C4FF", "#BDB2FF", "#FFC6FF"]

    # Create a color cycler for the columns
    color_cycler = itertools.cycle(PASTEL_COLORS)

    console = Console()

    # --- Special handling for a single dictionary for a cleaner Key-Value look ---
    if isinstance(data, dict):
        table = Table(
            title=f"[bold #BDB2FF]{title}",  # Title style: Soft, bold lavender
            show_header=True,
            header_style="bold #FFD6A5",  # Header style: Bold pastel orange
            border_style="#BDB2FF",        # Border style: Soft lavender
            show_lines=True,
            row_styles=[Style(bgcolor="#2E2E3A"), Style(bgcolor="#20202A")] # Subtle dark alternating rows
        )
        table.add_column("Key", style="#9BF6FF", overflow="fold")   # Key column: Pastel cyan
        table.add_column("Value", style="#CAFFBF", overflow="fold") # Value column: Pastel green

        for key, value in data.items():
            table.add_row(str(key), str(value))

        print("\n")  # extra padding
        console.print(table)
        print("\n")
        return

    # --- Standard handling for a list of dictionaries (tabular data) ---
    if isinstance(data, list) and all(isinstance(item, dict) for item in data):
        table_data = data
    else:
        print("Error: Input must be a single dictionary or a list of dictionaries.")
        return

    headers = list(table_data[0].keys())

    table = Table(
        title=f"[bold #BDB2FF]{title}",
        show_header=True,
        header_style="bold #FFD6A5",
        border_style="#BDB2FF",
        show_lines=True,
        # Alternating row styles for readability. These are subtle dark backgrounds.
        # For light terminals, you might prefer: row_styles=["#F8F8FF", "#F0F0F0"]
        row_styles=[Style(bgcolor="#2E2E3A"), Style(bgcolor="#20202A")]
    )

    # Add columns with cycling pastel colors
    for header in headers:
        table.add_column(header, style=next(color_cycler), overflow="fold")

    # Add data rows
    for row in table_data:
        values = [str(row.get(header, "")) for header in headers]
        table.add_row(*values)

    # extra padding
    print("\n")
    console.print(table)   # resurn the result
    print("\n")

def print_summary(results):
    if not results: return
    print("\n\n" + "="*80)
    print(" " * 30 + "Recon Batch Summary")
    print("="*80)
    max_recon = max(len(r['recon_name']) for r, recon_result in results) if results else 10
    max_run_id = max(len(str(r['run_id'])) for r, recon_result in results) if results else 10
    print(f"| {'Recon Name'.ljust(max_recon)} | {'Run ID'.ljust(max_run_id)} | Status    | Duration | Details")
    print(f"|-{'-'*max_recon}-|-{'-'*max_run_id}-|-----------|----------|---------")
    success_count = 0
    for r, recon_results in results:
        if r['status'] == "✅ SUCCESS": success_count += 1
        duration_str = f"{r['duration_sec']}s".rjust(7)
        details_str = r['details'][:50]
        print(f"| {r['recon_name'].ljust(max_recon)} | {str(r['run_id']).ljust(max_run_id)} | {r['status']} | {duration_str} | {details_str}")
    total_jobs = len(results)
    print("="*80)
    print(f"Summary: {success_count}/{total_jobs} jobs completed successfully.")
    print("="*80 + "\n")
