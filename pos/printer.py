from escpos.printer import Usb, Network, Serial

# Example: USB Connection
def get_printer():
    try:
        # Replace with your printer's vendor/product IDs
        return Usb(0x04b8, 0x0202)  # Example: Epson TM-T20
    except Exception as e:
        print("Printer connection failed:", e)
        return None
