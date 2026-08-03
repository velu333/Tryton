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
        "ui": specification["ui"], 
        "display_field": ( specification["ui"]["display_field"] ),
        "artifacts": specification["artifacts"], 
        "validation": specification["validation"],
    }

    return normalized

def generate_model_py(specification): 
    """ 
    Generate the sale.py or purchase.py or party.py extension code from the specification. 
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

    Args:
        specification:
            Normalized specification.

    Returns:
        Generated tryton.cfg content.
    """

    extension_module = specification["extension_module"]

    dependency = specification["module"]

    artifacts = specification["artifacts"]

    if "tryton.cfg" not in artifacts:
        raise ValueError(
            "tryton.cfg is not listed in the required artifacts."
        )

    xml_files = [
        artifact
        for artifact in artifacts
        if artifact.endswith(".xml")
        and "/" not in artifact
    ]

    if not xml_files:
        raise ValueError(
            "At least one XML file is required."
        )

    xml_section = "\n".join(
        " " + xml_file
        for xml_file in xml_files
    )

    return (
        "[tryton]\n"
        "version=7.6.0\n"
        "\n"
        "depends:\n"
        " "
        + dependency
        + "\n"
        "\n"
        "xml:\n"
        + xml_section
        + "\n"
    )


def generate_init_py(specification):
    """
    Generate the __init__.py file from the specification.

    Args:
        specification:
            Normalized specification.

    Returns:
        Generated __init__.py content.
    """

    if "__init__.py" not in specification["artifacts"]:
        raise ValueError(
            "__init__.py is not listed in the required artifacts."
        )

    python_file = specification["module"]
    class_name = specification["class_name"]

    python_artifact = python_file + ".py"

    if python_artifact not in specification["artifacts"]:
        raise ValueError(
            python_artifact
            + " is required for the model extension."
        )

    return (
        "from trytond.pool import Pool\n"
        "\n"
        "from . import "
        + python_file
        + "\n"
        "\n"
        "\n"
        "def register():\n"
        "    pool = Pool()\n"
        "    pool.register(\n"
        "        "
        + python_file
        + "."
        + class_name
        + ",\n"
        "        type_=\"model\",\n"
        "        module=\""
        + specification["extension_module"]
        + "\",\n"
        "    )\n"
    )

def generate_view_xml(specification):
    """
    Generate the module XML file from the specification.

    Args:
        specification:
            Normalized specification.

    Returns:
        Generated XML content.
    """

    module = specification["module"]

    xml_file = (
        module
        + ".xml"
    )

    if xml_file not in specification["artifacts"]:
        raise ValueError(
            xml_file
            + " is not listed in the required artifacts."
        )

    ui = specification["ui"]

    form_extension = any(
        key.startswith("extend_")
        and value is True
        for key, value in ui.items()
        if isinstance(value, bool)
    )

    if not form_extension:
        raise ValueError(
            "Form extension is required for this feature."
        )

    model = specification["model"]

    view_name = (
        module
        + "_view_form"
    )

    return (
        '<?xml version="1.0"?>\n'
        '<tryton>\n'
        '    <data>\n'
        '        <record model="ir.ui.view" '
        'id="'
        + view_name
        + '">\n'
        '            <field name="model">'
        + model
        + '</field>\n'
        '            <field name="inherit" '
        'ref="'
        + module
        + "."
        + view_name
        + '"/>\n'
        '            <field name="name">'
        + module
        + '_form</field>\n'
        '        </record>\n'
        '    </data>\n'
        '</tryton>\n'
    )

def generate_form_xml(specification):
    """
    Generate the view/<module>_form.xml file.

    Args:
        specification:
            Normalized specification.

    Returns:
        Generated form XML content.
    """

    module = specification["module"]

    form_artifact = (
        "view/"
        + module
        + "_form.xml"
    )

    if form_artifact not in specification["artifacts"]:
        raise ValueError(
            form_artifact
            + " is not listed in the required artifacts."
        )

    ui = specification["ui"]

    form_extension = any(
        key.startswith("extend_")
        and value is True
        for key, value in ui.items()
        if isinstance(value, bool)
    )

    if not form_extension:
        raise ValueError(
            "Form extension is required."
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
    module = specification["module"]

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

    generated_artifacts[module + ".py"] = (
        generate_model_py(
            specification
        )
    )

    generated_artifacts[module + ".xml"] = (
        generate_view_xml(
            specification
        )
    )

    generated_artifacts[
        "view/"
        + module
        + "_form.xml"
    ] = generate_form_xml(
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

    module_name = specification["module"]

    python_file = (
        module_name
        + ".py"
    )

    model_py_path = (
        module_directory
        / python_file
    )

    content = model_py_path.read_text(
        encoding="utf-8"
    )

    field_name = specification[
        "field_name"
    ]

    field_type = specification[
        "field_type"
    ]

    expected_field = (
        field_name
        + " = fields."
        + field_type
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

    module_name = specification["module"]

    python_file = (
        module_name
        + ".py"
    )

    model_py_path = (
        module_directory
        / python_file
    )

    content = model_py_path.read_text(
        encoding="utf-8"
    )

    tryton_model = specification[
        "model"
    ]

    class_name = specification[
        "class_name"
    ]

    required_patterns = [
        "from trytond.pool import PoolMeta",
        (
            "class "
            + class_name
            + "(metaclass=PoolMeta):"
        ),
        (
            '__name__ = "'
            + tryton_model
            + '"'
        ),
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
    Validate that the generated form view
    contains the required field.
    """

    module_directory = (
        Path(output_directory)
        / specification["extension_module"]
    )

    module_name = specification["module"]

    view_path = (
        module_directory
        / "view"
        / (module_name + "_form.xml")
    )

    content = view_path.read_text(
        encoding="utf-8"
    )

    field_name = specification[
        "validation"
    ]["view_contains_field"]

    if (
        'name="'
        + field_name
        + '"'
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

    specification_file = (
        "specifications/purchase/purchase_notes.yaml"
    )

    # 1. Load specification
    specification = load_specification(
        specification_file
    )

    # 2. Normalize specification
    normalized_specification = normalize_specification(
        specification
    )

    # 3. Generate artifacts
    generated_artifacts = generate_artifacts(
        normalized_specification
    )

    # 4. Write artifacts
    write_artifacts(
        normalized_specification,
        "generated_modules",
        generated_artifacts,
    )

    # 5. Validate generated module
    validation_success = validate_specification(
        normalized_specification,
        "generated_modules",
    )

    print("\n" + "=" * 80)
    print("SPEC-DRIVEN GENERATION RESULT")
    print("=" * 80)

    if validation_success:

        print(
            "SUCCESS: Generated implementation "
            "satisfies the specification."
        )

    else:

        print(
            "FAILURE: Generated implementation "
            "does not satisfy the specification."
        )