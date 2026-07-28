# Pharma ERP Spec-Driven Coding Example

This project demonstrates a simple spec-driven coding workflow for a Tryton ERP customization.

## Workflow

The system takes a structured YAML specification and uses it to:

1. Load the specification
2. Normalize the specification
3. Generate the required Tryton artifacts
4. Write the generated artifacts to the output directory
5. Validate the generated implementation against the specification

The workflow is:

```text
YAML Specification
        |
        v
Load Specification
        |
        v
Normalize Specification
        |
        v
Generate Artifacts
        |
        v
Write Artifacts
        |
        v
Validate Specification
        |
        v
PASS / FAIL
```

## Example

The example adds a `customer_order_ref` field to the Tryton `sale.sale` model using a custom extension module.

The specification defines:

* Target module: `sale`
* Target model: `sale.sale`
* Target class: `Sale`
* Operation: `extend_model`
* Field: `customer_order_ref`
* Field type: `Char`
* Extension module: `pharma_sale_extension`
* PoolMeta extension
* Sale form view extension

## Project Structure

```text
pharma-erp-spec/
|
├── .gitignore
├── requirements.txt
├── spec_loader.py
|
├── specifications/
|   └── sale/
|       └── customer_order_ref.yaml
|
└── generated_modules/
```

## Setup

Create a Python virtual environment:

```powershell
python -m venv .venv
```

Activate the virtual environment:

```powershell
.venv\Scripts\Activate.ps1
```

Install the required dependencies:

```powershell
pip install -r requirements.txt
```

## Run

Run the specification-driven generation pipeline:

```powershell
python spec_loader.py
```

## Expected Result

The pipeline should generate the following artifacts:

```text
generated_modules/
└── pharma_sale_extension/
    ├── tryton.cfg
    ├── __init__.py
    ├── sale.py
    ├── sale.xml
    └── view/
        └── sale_form.xml
```

The validation should report:

```text
artifacts: PASS
model_field: PASS
poolmeta: PASS
module_dependency: PASS
view_field: PASS

OVERALL RESULT: PASS
```

The final result should be:

```text
SUCCESS: Generated implementation satisfies the specification.
```
