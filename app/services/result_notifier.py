import jinja2
from decimal import Decimal
from datetime import datetime
import os
from notification_service import NotificationClient, EmailRequest, BackendError
from config.settings import DISPLAY_COLUMNS

def format_data_value(value):
    """Helper to make raw data look nice in HTML"""
    if isinstance(value, Decimal):
        # Convert Decimal to float for formatting logic
        val_float = float(value)
        # If it's a whole number like 10000.0, print 10,000
        if val_float.is_integer():
            # return "{:,.0f}".format(val_float)
            return int(val_float)
        # return "{:,.2f}".format(val_float)
        return int(val_float)


    if isinstance(value, float):
        if value.is_integer():
            return "{:,.0f}".format(value)
            # return int(value)
        return "{:,.2f}".format(value)
        # return int(value)

    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")

    return str(value)

def generate_dq_email(records):
    """
    Takes a list of raw dictionary records, cleans them,
    and renders the Jinja template.
    """

    # 0. Debug
    # print(records)

    # for rec in records :
    #     for key, vol in rec.items() :
    #         print(key, type(key), vol, type(vol))

    # 1. DEFINE COLUMNS TO SHOW
    # Mapping: { 'RAW_KEY': 'Display Name' }
    # {
    #     'ID': 'ID',
    #     'RULE_NAME': 'Rule Name',
    #     #'RULE_DESCRIPTION': 'Description', # Often too long for tables, maybe skip?
    #     'Count A': 'Count A',
    #     'Count B': 'Count B',
    #     '% Discrepancy': '% Disc.',
    #     'STAT_HISTORY_Status': 'Status',
    #     'Execution_Time': 'Exec Time'
    # }
    display_columns = DISPLAY_COLUMNS

    # 2. CLEAN DATA
    cleaned_data = []
    for row in records:
        cleaned_row = {}
        for key, value in row.items():
            cleaned_row[key] = format_data_value(value)
        cleaned_data.append(cleaned_row)

    # 3. SETUP JINJA
    # Assuming template is in the same directory
    template_loader = jinja2.FileSystemLoader(searchpath="app/templates")
    template_env = jinja2.Environment(loader=template_loader)
    template = template_env.get_template("dq_email_template.html")

    # 4. RENDER
    context = {
        "subject": "BQ Rule Execution Report",
        "title": "Bill Quality Execution Results",
        "execution_date": datetime.now().strftime("%B %d, %Y"),
        "display_columns": display_columns,
        "data": cleaned_data
    }

    # print(context)

    html_output = template.render(context)
    return html_output


def notify(results, environment=None) :
    """
    Send notification email with recon results.
    
    Args:
        results: List of recon result dictionaries
        environment: Target environment name (e.g., 'E1', 'E2', 'E3')
    """
    html_result = generate_dq_email(results)

    # Build subject line with environment if provided
    if environment:
        subject = f"[{environment}] Bill Quality Recon Results"
    else:
        subject = "Bill Quality Recon Results"

    client = NotificationClient()
    email = EmailRequest(
        to_recipients=["sankette@amdocs.com", "harshda@amdocs.com","shivpatk@amdocs.com"],
        cc_recipients=["sankette@amdocs.com"],
        subject=subject,
        body=html_result,
        # attachment_path=attachment_path
    )

    try:
        print("Attempting to send email via Notification Service...")
        client.send_email(email)
        print("--- Email dispatch command sent successfully! ---")
    except BackendError as e:
        print(f"\nERROR: Failed to send notification.")
        print(f"Reason: {e}")
        # Here you could add fallback logic, e.g., log to a file or try another service.
    except Exception as e:
        print(f"\nAn unexpected error occurred: {e}")
