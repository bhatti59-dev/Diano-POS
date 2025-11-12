from .printer import get_printer
from decimal import Decimal

def print_sale_receipt(sale):
    printer = get_printer()
    if not printer:
        return False
    try:
        # Header
        printer.set(align="center", text_type="B", width=2, height=2)
        printer.text("DIANO PAINTS\n")
        printer.set(align="center", text_type="B")
        printer.text("Official Receipt\n")
        printer.text("==============================\n")

        # Details
        printer.set(align="left", text_type="normal")
        printer.text(f"Customer : {sale.customer.name}\n")
        printer.text(f"Product  : {sale.product.name}\n")
        printer.text(f"Quantity : {sale.quantity}\n")

        unit_price = f"{Decimal(sale.unit_price):,.2f}"
        final_price = f"{Decimal(sale.final_price):,.2f}"
        printer.text(f"Unit Price: Rs. {unit_price}\n")
        printer.text(f"Total     : Rs. {final_price}\n")

        printer.text(f"Date     : {sale.sale_date.strftime('%Y-%m-%d %H:%M')}\n")
        printer.text("==============================\n")

        # Footer
        printer.set(align="center", text_type="B")
        printer.text("Thank you for shopping!\n")
        printer.text("Visit Again!\n")
        printer.cut()
        return True
    except Exception as e:
        print("🖨️ Printing error:", e)
        return False
