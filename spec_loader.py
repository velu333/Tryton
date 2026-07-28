import yaml
from pathlib import Path


def load_specification(path):
    """
    Load a YAML specification file.

    Args:
        path: Path to the YAML specification.

    Returns:
        Dictionary containing the specification.
    """
    with open(path, "r", encoding="utf-8") as file:
        specification = yaml.safe_load(file)

    return specification


def normalize_specification(specification): 
    """ 
    Convert the nested YAML specification into a normalized structure. 

    Args: specification: Raw specification loaded from YAML. 

    Returns: Dictionary containing normalized feature information. 
    """
    normalized = { 
        "feature_name": specification["feature"]["name"],
        "module": specification["target"]["module"], 
        "model": specification["target"]["model"], 
        "class_name": specification["target"]["class"],
        "operation": specification["change"]["operation"], 
        "field_name": specification["change"]["field"]["name"],
        "field_type": specification["change"]["field"]["type"], 
        "field_label": specification["change"]["field"]["label"],
        "extension_module": ( 
             specification["implementation"]["extension_module"] 
        ),
        "use_poolmeta": ( 
            specification["implementation"]["use_poolmeta"] 
        ),
        "modify_standard_module": ( specification["implementation"]["modify_standard_module"] ), 
        "extend_sale_form": ( specification["ui"]["extend_sale_form"] ), 
        "display_field": ( specification["ui"]["display_field"] ),
        "artifacts": specification["artifacts"], "validation": specification["validation"],
    }

    return normalized

def generate_sale_py(specification): 
    """ 
    Generate the sale.py extension code from the specification. 
    Args: specification: Normalized specification. 
    Returns: Generated Python source code.
    """
    if specification["operation"] != "extend_model": 
        raise ValueError( "Unsupported operation: " + specification["operation"] )
    if not specification["use_poolmeta"]:
        raise ValueError( "PoolMeta is required for model extension." )

    field_name = specification["field_name"] 
    field_type = specification["field_type"] 
    field_label = specification["field_label"] 
    model = specification["model"]
    class_name = specification["class_name"]

    return ( 
        "from trytond.model import fields\n" 
        "from trytond.pool import PoolMeta\n" 
        "\n" 
        "\n" 
        "class " 
        + class_name 
        + "(metaclass=PoolMeta):\n" 
        " __name__ = \"" 
        + model +
        "\"\n"
        "\n" 
        " " 
        + field_name 
        + " = fields." 
        + field_type 
        + "(\n" 
        " \"" 
        + field_label 
        + "\",\n" 
        " )\n" )


def generate_tryton_cfg(specification): 
    """
    Generate the tryton.cfg file from the specification.
    Args: specification: 
    Normalized specification. 
    Returns: Generated tryton.cfg content.
    """
    extension_module = specification["extension_module"] 
    dependency = specification["module"]
    if "tryton.cfg" not in specification["artifacts"]: 
        raise ValueError( 
            "tryton.cfg is not listed in the required artifacts."
        )
    if "sale.xml" not in specification["artifacts"]: 
        raise ValueError( "sale.xml is required for the view extension." )
    
    return ( "[tryton]\n" "version=7.6.0\n" "\n" "depends:\n" " " + dependency + "\n" "\n" "xml:\n" " sale.xml\n" )



def generate_init_py(specification):
    """
    Generate the __init__.py file from the specification.

    Args:
        specification: Normalized specification.

    Returns:
        Generated __init__.py content.
    """
    if "__init__.py" not in specification["artifacts"]:
        raise ValueError(
            "__init__.py is not listed in the required artifacts."
        )

    if "sale.py" not in specification["artifacts"]:
        raise ValueError(
            "sale.py is required for the Sale model extension."
        )

    return (
        "from trytond.pool import Pool\n"
        "\n"
        "from . import sale\n"
        "\n"
        "\n"
        "def register():\n"
        "    pool = Pool()\n"
        "    pool.register(\n"
        "        sale.Sale,\n"
        "        type_=\"model\",\n"
        "        module=\""
        + specification["extension_module"]
        + "\",\n"
        "    )\n"
    )



def generate_sale_xml(specification):
    """
    Generate the sale.xml file from the specification.

    Args:
        specification: Normalized specification.

    Returns:
        Generated sale.xml content.
    """
    if "sale.xml" not in specification["artifacts"]:
        raise ValueError(
            "sale.xml is not listed in the required artifacts."
        )

    if not specification["extend_sale_form"]:
        raise ValueError(
            "Sale form extension is required for this feature."
        )

    model = specification["model"]
    extension_module = specification["extension_module"]

    return (
        '<?xml version="1.0"?>\n'
        '<tryton>\n'
        '    <data>\n'
        '        <record model="ir.ui.view" '
        'id="sale_view_form">\n'
        '            <field name="model">'
        + model
        + '</field>\n'
        '            <field name="inherit" '
        'ref="sale.sale_view_form"/>\n'
        '            <field name="name">sale_form</field>\n'
        '        </record>\n'
        '    </data>\n'
        '</tryton>\n'
    )


def generate_sale_form_xml(specification):
    """
    Generate the view/sale_form.xml file from the specification.

    Args:
        specification: Normalized specification.

    Returns:
        Generated sale_form.xml content.
    """
    if "view/sale_form.xml" not in specification["artifacts"]:
        raise ValueError(
            "view/sale_form.xml is not listed "
            "in the required artifacts."
        )

    if not specification["extend_sale_form"]:
        raise ValueError(
            "Sale form extension is required."
        )

    field_name = specification["display_field"]

    if field_name != specification["field_name"]:
        raise ValueError(
            "The UI field does not match the field "
            "defined in the change specification."
        )

    return (
        '<?xml version="1.0"?>\n'
        '<data>\n'
        '    <xpath expr="/form" position="inside">\n'
        '        <label name="'
        + field_name
        + '"/>\n'
        '        <field name="'
        + field_name
        + '"/>\n'
        '    </xpath>\n'
        '</data>\n'
    )



def generate_artifacts(
    specification,
):
    """
    Generate all required artifacts from
    the normalized specification.

    Args:
        specification: Normalized specification.

    Returns:
        Dictionary mapping artifact paths
        to generated content.
    """
    generated_artifacts = {}

    generated_artifacts["tryton.cfg"] = (
        generate_tryton_cfg(
            specification
        )
    )

    generated_artifacts["__init__.py"] = (
        generate_init_py(
            specification
        )
    )

    generated_artifacts["sale.py"] = (
        generate_sale_py(
            specification
        )
    )

    generated_artifacts["sale.xml"] = (
        generate_sale_xml(
            specification
        )
    )

    generated_artifacts[
        "view/sale_form.xml"
    ] = generate_sale_form_xml(
        specification
    )

    return generated_artifacts


def write_artifacts(
    specification,
    output_directory,
    generated_artifacts,
):
    """
    Write generated artifacts to the extension module directory.

    Args:
        specification: Normalized specification.
        output_directory: Root directory for the extension module.
        generated_artifacts: Dictionary mapping artifact paths
            to generated content.
    """
    output_directory = Path(output_directory)

    extension_module = specification["extension_module"]

    module_directory = (
        output_directory / extension_module
    )

    for artifact, content in generated_artifacts.items():

        artifact_path = (
            module_directory / artifact
        )

        artifact_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        artifact_path.write_text(
            content,
            encoding="utf-8",
        )

        print(
            "Created:",
            artifact_path,
        )

    """
    generated_artifacts = {
        "tryton.cfg": tryton_cfg,
        "__init__.py": init_py,
        "sale.py": sale_py,
        "sale.xml": sale_xml,
        "view/sale_form.xml": sale_form_xml,
    }
    """




def validate_artifacts(
    specification,
    output_directory,
):
    """
    Validate that all required artifacts were generated.

    Args:
        specification: Normalized specification.
        output_directory: Root directory containing
            generated modules.

    Returns:
        True if all artifacts exist.
    """
    output_directory = Path(output_directory)

    extension_module = specification[
        "extension_module"
    ]

    module_directory = (
        output_directory / extension_module
    )

    missing_artifacts = []

    for artifact in specification["artifacts"]:

        artifact_path = (
            module_directory / artifact
        )

        if not artifact_path.exists():
            missing_artifacts.append(
                artifact
            )

    if missing_artifacts:

        print(
            "Validation failed."
        )

        print(
            "Missing artifacts:"
        )

        for artifact in missing_artifacts:
            print(
                "-",
                artifact,
            )

        return False

    print(
        "Artifact validation successful."
    )

    return True



def validate_model_field(
    specification,
    output_directory,
):
    """
    Validate that the generated model contains
    the required field with the expected type.
    """
    module_directory = (
        Path(output_directory)
        / specification["extension_module"]
    )

    sale_py_path = (
        module_directory
        / "sale.py"
    )

    content = sale_py_path.read_text(
        encoding="utf-8"
    )

    field_name = specification[
        "field_name"
    ]

    field_type = specification[
        "field_type"
    ]

    expected_field = (
        f"{field_name} = fields.{field_type}"
    )

    if expected_field not in content:

        print(
            "Model field validation failed."
        )

        print(
            "Expected:",
            expected_field,
        )

        return False

    print(
        "Model field validation successful."
    )

    return True


def validate_poolmeta_extension(
    specification,
    output_directory,
):
    """
    Validate that the generated model extension
    uses PoolMeta and targets the correct Tryton model.
    """
    module_directory = (
        Path(output_directory)
        / specification["extension_module"]
    )

    sale_py_path = (
        module_directory
        / "sale.py"
    )

    content = sale_py_path.read_text(
        encoding="utf-8"
    )

    tryton_model = specification[
        "model"
    ]

    required_patterns = [
        "from trytond.pool import PoolMeta",
        "class Sale(metaclass=PoolMeta):",
        f'__name__ = "{tryton_model}"',
    ]

    missing_patterns = []

    for pattern in required_patterns:

        if pattern not in content:
            missing_patterns.append(
                pattern
            )

    if missing_patterns:

        print(
            "PoolMeta extension validation failed."
        )

        print(
            "Missing patterns:"
        )

        for pattern in missing_patterns:
            print(
                "-",
                pattern,
            )

        return False

    print(
        "PoolMeta extension validation successful."
    )

    return True


def validate_module_dependency(
    specification,
    output_directory,
):
    """
    Validate that tryton.cfg declares the required
    standard module dependency.
    """
    module_directory = (
        Path(output_directory)
        / specification["extension_module"]
    )

    tryton_cfg_path = (
        module_directory
        / "tryton.cfg"
    )

    content = tryton_cfg_path.read_text(
        encoding="utf-8"
    )

    required_dependency = specification[
        "validation"
    ]["module_dependency"]

    if required_dependency not in content:

        print(
            "Module dependency validation failed."
        )

        print(
            "Missing dependency:",
            required_dependency,
        )

        return False

    print(
        "Module dependency validation successful."
    )

    return True


def validate_view_field(
    specification,
    output_directory,
):
    """
    Validate that the generated Sale form view
    contains the required field.
    """
    module_directory = (
        Path(output_directory)
        / specification["extension_module"]
    )

    view_path = (
        module_directory
        / "view"
        / "sale_form.xml"
    )

    content = view_path.read_text(
        encoding="utf-8"
    )

    field_name = specification[
        "validation"
    ]["view_contains_field"]

    if (
        f'name="{field_name}"'
        not in content
    ):

        print(
            "View field validation failed."
        )

        print(
            "Missing field:",
            field_name,
        )

        return False

    print(
        "View field validation successful."
    )

    return True



def validate_specification(
    specification,
    output_directory,
):
    """
    Validate all generated artifacts against
    the normalized specification.
    """
    results = {}

    results["artifacts"] = validate_artifacts(
        specification,
        output_directory,
    )

    results["model_field"] = validate_model_field(
        specification,
        output_directory,
    )

    results["poolmeta"] = validate_poolmeta_extension(
        specification,
        output_directory,
    )

    results["module_dependency"] = (
        validate_module_dependency(
            specification,
            output_directory,
        )
    )

    results["view_field"] = validate_view_field(
        specification,
        output_directory,
    )

    print("\n" + "=" * 80)
    print("SPECIFICATION VALIDATION")
    print("=" * 80)

    overall_success = True

    for name, success in results.items():

        status = (
            "PASS"
            if success
            else "FAIL"
        )

        print(
            f"{name}: {status}"
        )

        if not success:
            overall_success = False

    print("-" * 80)

    if overall_success:
        print(
            "OVERALL RESULT: PASS"
        )
    else:
        print(
            "OVERALL RESULT: FAIL"
        )

    return overall_success


if __name__ == "__main__":

    # 1. Load specification
    specification = load_specification(
        "specifications/sale/customer_order_ref.yaml"
    )

    # 2. Normalize specification
    normalized_specification = normalize_specification( specification )

    # 3. Generate artifacts
    # sale_py = generate_sale_py( normalized_specification )    
    # tryton_cfg = generate_tryton_cfg( normalized_specification )
    # init_py = generate_init_py( normalized_specification )
    # sale_xml = generate_sale_xml( normalized_specification ) 
    # sale_form_xml = generate_sale_form_xml( normalized_specification )

    generated_artifacts = generate_artifacts( normalized_specification )
    
    # 4. Collect generated artifacts
    """
    generated_artifacts = {
        "tryton.cfg": tryton_cfg,
        "__init__.py": init_py,
        "sale.py": sale_py,
        "sale.xml": sale_xml,
        "view/sale_form.xml": sale_form_xml,
    }
    """

    # 5. Write artifacts to disk
    write_artifacts(
        normalized_specification,
        "generated_modules",
        generated_artifacts,
    )

    # 6. Validate artifacts
    validation_success = validate_artifacts( normalized_specification, "generated_modules", )

    # 7. Validate model field
    model_validation_success = validate_model_field( normalized_specification, "generated_modules", )

    # 8. Pool mete data validation
    poolmeta_validation_success = ( validate_poolmeta_extension( normalized_specification, "generated_modules", ) )

    # 9. Tryton config file validation
    dependency_validation_success = ( validate_module_dependency( normalized_specification, "generated_modules", ) )

    # 10. Validate the XML view
    view_validation_success = ( validate_view_field( normalized_specification, "generated_modules", ) )

    # 11. Validate all
    validation_success = validate_specification( normalized_specification, "generated_modules", )
    print("\n" + "=" * 80) 
    print("SPEC-DRIVEN GENERATION RESULT") 
    print("=" * 80)

    if validation_success: 
        print( "SUCCESS: Generated implementation " "satisfies the specification." )

    else: 
        print( "FAILURE: Generated implementation " "does not satisfy the specification." )

    