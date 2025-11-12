from django.db import migrations

def create_categories_and_products(apps, schema_editor):
    Category = apps.get_model("pos", "Category")
    Product = apps.get_model("pos", "Product")

    # Main categories
    emulsion = Category.objects.create(name="Emulsion")
    weather = Category.objects.create(name="Weather")
    wallputty = Category.objects.create(name="Wall Putty")
    primer = Category.objects.create(name="Primer")
    gutka = Category.objects.create(name="Gutka")

    # Emulsion
    emulsion_sv = Category.objects.create(name="Emulsion Bucket SV", parent=emulsion)
    emulsion_eco_bkt = Category.objects.create(name="Emulsion Bucket Eco", parent=emulsion)
    emulsion_eco_bag = Category.objects.create(name="Emulsion Bag Eco", parent=emulsion)

    Product.objects.create(name="Emulsion Bucket SV", cost_price=1000, unit_price=1250, category=emulsion_sv)
    Product.objects.create(name="Emulsion Bucket Eco", cost_price=800, unit_price=1000, category=emulsion_eco_bkt)
    Product.objects.create(name="Emulsion Bag Eco", cost_price=2200, unit_price=2550, category=emulsion_eco_bag)

    # Weather
    weather_bkt = Category.objects.create(name="Weather Bucket", parent=weather)
    weather_qtr = Category.objects.create(name="Weather Quarter", parent=weather)
    weather_gal = Category.objects.create(name="Weather Gallon", parent=weather)

    Product.objects.create(name="Weather Bucket", cost_price=1150, unit_price=1400, category=weather_bkt)
    Product.objects.create(name="Weather Quarter", cost_price=900, unit_price=1050, category=weather_qtr)
    Product.objects.create(name="Weather Gallon", cost_price=300, unit_price=350, category=weather_gal)

    # Wall Putty
    wp_bag = Category.objects.create(name="Wall Putty Bag", parent=wallputty)
    wp_sv_bkt = Category.objects.create(name="Wall Putty Bucket SV", parent=wallputty)
    wp_sp_bkt = Category.objects.create(name="Wall Putty Bucket SP", parent=wallputty)
    wp_ext = Category.objects.create(name="Wall Putty Exterior", parent=wallputty)
    wp_sp_gal = Category.objects.create(name="Wall Putty Gallon SP", parent=wallputty)
    wp_sv_bag = Category.objects.create(name="Wall Putty Bag SV", parent=wallputty)
    wp_sp_bag = Category.objects.create(name="Wall Putty Bag SP", parent=wallputty)

    Product.objects.create(name="Wall Putty Bag", cost_price=900, unit_price=1050, category=wp_bag)
    Product.objects.create(name="Wall Putty Bucket SV", cost_price=1400, unit_price=1650, category=wp_sv_bkt)
    Product.objects.create(name="Wall Putty Bucket SP", cost_price=1200, unit_price=1450, category=wp_sp_bkt)
    Product.objects.create(name="Wall Putty Exterior", cost_price=1400, unit_price=1650, category=wp_ext)
    Product.objects.create(name="Wall Putty Gallon SP", cost_price=420, unit_price=500, category=wp_sp_gal)
    Product.objects.create(name="Wall Putty Bag SV", cost_price=1700, unit_price=1950, category=wp_sv_bag)
    Product.objects.create(name="Wall Putty Bag SP", cost_price=1700, unit_price=1950, category=wp_sp_bag)

    # Primer
    primer_ext = Category.objects.create(name="Primer Exterior", parent=primer)
    primer_int = Category.objects.create(name="Primer Interior", parent=primer)
    primer_ext_gal = Category.objects.create(name="Primer Exterior Gallon", parent=primer)
    primer_int_gal = Category.objects.create(name="Primer Interior Gallon", parent=primer)

    Product.objects.create(name="Primer Exterior", cost_price=1150, unit_price=1350, category=primer_ext)
    Product.objects.create(name="Primer Interior", cost_price=1000, unit_price=1250, category=primer_int)
    Product.objects.create(name="Primer Exterior Gallon", cost_price=330, unit_price=400, category=primer_ext_gal)
    Product.objects.create(name="Primer Interior Gallon", cost_price=330, unit_price=400, category=primer_int_gal)

    # Gutka (no subcategories)
    Product.objects.create(name="Gutka", cost_price=1500, unit_price=1750, category=gutka)


def delete_categories_and_products(apps, schema_editor):
    Category = apps.get_model("pos", "Category")
    Product = apps.get_model("pos", "Product")
    Product.objects.all().delete()
    Category.objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [("pos", "0001_initial")]  # adjust if needed
    operations = [migrations.RunPython(create_categories_and_products, delete_categories_and_products)]
