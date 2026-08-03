# Pharma Purchase 1

A custom Tryton module that extends the standard **Purchase** module by adding a new field named **Purchaser Notes** to the Purchase form.

## Feature

Adds a new `Char` field:

* **Field Name:** `purchaser_notes`
* **Label:** Purchaser Notes

The field is added to the `purchase.purchase` model using `PoolMeta` and displayed on the standard Purchase form through a view extension.

## Module Structure

```text
pharma_purchase_1/
├── __init__.py
├── tryton.cfg
├── purchase.py
├── purchase.xml
└── view/
    └── purchase_form.xml
```

## Files

### `purchase.py`

Extends the standard `purchase.purchase` model using `PoolMeta`.

Adds the following field:

```python
purchaser_notes = fields.Char("Purchaser Notes")
```

### `purchase.xml`

Registers the inherited Purchase form view.

### `view/purchase_form.xml`

Extends the standard Purchase form and displays the new field using an XPath expression.

### `__init__.py`

Registers the extended `Purchase` model with Tryton.

### `tryton.cfg`

Declares the module metadata, dependency on the standard `purchase` module, and the XML files loaded by the module.

## Prerequisites

* Tryton 7.6
* PostgreSQL
* Docker (recommended)

## Installation

Copy the module into the Tryton custom modules directory:

```text
custom_modules/
└── pharma_purchase_1/
```

Mount the module in `docker-compose.yml`:

```yaml
- ./custom_modules/pharma_purchase_1:/usr/local/lib/python3.11/dist-packages/trytond/modules/pharma_purchase_1
```

Restart the Tryton server:

```bash
docker compose down
docker compose up -d
```

Upgrade the module:

```bash
docker exec -it tryton-server bash
```

```bash
trytond-admin -d pharma_dev -u pharma_purchase_1
```

## Validation

After upgrading the module:

1. Open the Tryton client.
2. Navigate to **Purchases**.
3. Open or create a Purchase.
4. Verify that the **Purchaser Notes** field is visible on the Purchase form.
5. Save a record and confirm the value is stored correctly.

## Implementation Summary

| Item                | Value                         |
| ------------------- | ----------------------------- |
| Standard Module     | `purchase`                    |
| Extended Model      | `purchase.purchase`           |
| Extension Technique | `PoolMeta`                    |
| New Field           | `purchaser_notes`             |
| Field Type          | `Char`                        |
| View Extension      | `purchase.purchase_view_form` |

## Purpose

This module demonstrates how to extend a standard Tryton model without modifying the original source code. It serves as a simple example of implementing custom business fields using a separate extension module that remains compatible with future upgrades of the standard Purchase module.
