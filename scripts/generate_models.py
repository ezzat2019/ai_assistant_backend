
import argparse
import ast
import json
import keyword
import os
import re
import sys

from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import MetaData, create_engine
from sqlalchemy.engine import URL
from sqlalchemy.exc import SQLAlchemyError
from sqlacodegen.generators import DeclarativeGenerator


MARKER = "# AUTO-GENERATED FILE - DO NOT EDIT"


def parse_arguments():

    parser = argparse.ArgumentParser(
        description="Generate SQLAlchemy ORM models from PostgreSQL database schema."
    )

    parser.add_argument(
        "--output-dir",
        default="app/models",
        help="Directory where ORM models will be generated.",
    )

    parser.add_argument(
        "--env-file",
        default=".env",
        help="Path to the environment file.",
    )

    return parser.parse_args()


def get_database_url():

    database_url = os.getenv("DATABASE_URL")

    if database_url:
        return database_url

    required_variables = [
        "DB_USER",
        "DB_HOST",
        "DB_PORT",
        "DB_NAME",
    ]

    missing_variables = [
        variable
        for variable in required_variables
        if not os.getenv(variable)
    ]

    if missing_variables:
        raise RuntimeError(
            f"Missing database environment variables: {missing_variables}"
        )

    try:
        database_port = int(os.getenv("DB_PORT"))

    except ValueError:
        raise RuntimeError(
            "DB_PORT must be a valid integer."
        ) from None

    return URL.create(
        "postgresql+psycopg",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD") or None,
        host=os.getenv("DB_HOST"),
        port=database_port,
        database=os.getenv("DB_NAME"),
    )


def get_module_name(table_name: str) -> str:

    name = re.sub(r"\W+", "_", table_name.lower())

    if not name:
        name = "generated_model"

    if name[0].isdigit():
        name = f"table_{name}"

    if keyword.iskeyword(name):
        name += "_"

    return name


def get_assigned_names(node):

    names = []

    if isinstance(node, ast.Assign):

        for target in node.targets:

            if isinstance(target, ast.Name):
                names.append(target.id)

    elif isinstance(node, ast.AnnAssign):

        if isinstance(node.target, ast.Name):
            names.append(node.target.id)

    elif isinstance(node, ast.ClassDef):

        names.append(node.name)

    return names


def generate_code():

    engine = None

    try:
        database_url = get_database_url()

        engine = create_engine(
            database_url,
            pool_pre_ping=True,
        )

        metadata = MetaData()

        with engine.connect() as connection:

            metadata.reflect(bind=connection)

            if not metadata.tables:
                raise RuntimeError(
                    "No tables found in the database schema."
                )

            generator = DeclarativeGenerator(
                metadata,
                connection,
                [],
            )

            return generator.generate()

    except SQLAlchemyError:

        raise RuntimeError(
            "Failed to connect to PostgreSQL or read the database schema. "
            "Please check your database configuration and permissions."
        ) from None

    finally:

        if engine is not None:
            engine.dispose()


def split_models(source_code: str):

    tree = ast.parse(source_code)

    imports = []
    base_class = None
    model_classes = []
    shared_nodes = []

    for node in tree.body:

        if isinstance(node, (ast.Import, ast.ImportFrom)):

            imports.append(ast.unparse(node))

        elif isinstance(node, ast.ClassDef):

            table_name = None

            for item in node.body:

                if isinstance(item, (ast.Assign, ast.AnnAssign)):

                    targets = (
                        item.targets
                        if isinstance(item, ast.Assign)
                        else [item.target]
                    )

                    if any(
                        isinstance(target, ast.Name)
                        and target.id == "__tablename__"
                        for target in targets
                    ):

                        table_name = ast.literal_eval(item.value)
                        break

            if table_name:

                model_classes.append((node, table_name))

            elif any(
                isinstance(base, ast.Name)
                and base.id == "DeclarativeBase"
                for base in node.bases
            ):

                base_class = node

            else:

                shared_nodes.append(node)

        else:

            shared_nodes.append(node)

    if base_class is None:
        raise RuntimeError(
            "Could not find Declarative Base class."
        )

    if not model_classes:
        raise RuntimeError(
            "No ORM models were generated."
        )

    return imports, base_class, model_classes, shared_nodes


def write_generated_file(
    path: Path,
    content: str,
    *,
    force: bool = False,
) -> bool:
    """
    Write a generated model file.

    Returns True when written, False when skipped because a hand-written
    (non-marked) file already exists. Pass force=True for package files
    like __init__.py that should always be refreshed from the schema.
    """

    if path.exists() and not force:

        existing = path.read_text(encoding="utf-8")

        if not existing.startswith(MARKER):

            print(
                f"  skip (hand-written): {path.name}"
            )
            return False

    final_content = (
        f"{MARKER}\n\n"
        f"{content.rstrip()}\n"
    )

    temporary_path = path.with_name(
        f".{path.name}.tmp"
    )

    try:

        temporary_path.write_text(
            final_content,
            encoding="utf-8",
        )

        temporary_path.replace(path)

    finally:

        if temporary_path.exists():
            temporary_path.unlink()

    return True


def write_manifest(path: Path, generated_files: list[str]):

    temporary_path = path.with_name(
        f".{path.name}.tmp"
    )

    try:

        temporary_path.write_text(
            json.dumps(generated_files, indent=4),
            encoding="utf-8",
        )

        temporary_path.replace(path)

    finally:

        if temporary_path.exists():
            temporary_path.unlink()


def main():

    args = parse_arguments()

    project_dir = Path.cwd()

    env_file = Path(args.env_file)

    if not env_file.is_absolute():
        env_file = project_dir / env_file

    load_dotenv(env_file)

    models_dir = Path(args.output_dir)

    if not models_dir.is_absolute():
        models_dir = project_dir / models_dir

    models_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    manifest_file = models_dir / ".generated_models.json"

    print("Reading database schema...")

    source_code = generate_code()

    (
        imports,
        base_class,
        models,
        shared_nodes,
    ) = split_models(source_code)

    base_name = base_class.name

    module_names = {}
    class_names = set()
    used_module_names = set()

    for node, table_name in models:

        module_name = get_module_name(table_name)

        if module_name in used_module_names:

            raise RuntimeError(
                f"Duplicate model module name: {module_name}"
            )

        used_module_names.add(module_name)

        module_names[node.name] = module_name
        class_names.add(node.name)

    import_block = "\n".join(imports)

    base_code = (
        "from sqlalchemy.orm import DeclarativeBase\n\n"
        f"{ast.unparse(base_class)}"
    )

    generated_files = []
    skipped_files = []

    base_path = models_dir / "base.py"

    if write_generated_file(base_path, base_code):
        generated_files.append(base_path.name)
    else:
        skipped_files.append(base_path.name)

    shared_names = []

    if shared_nodes:

        shared_names = [
            name
            for node in shared_nodes
            for name in get_assigned_names(node)
        ]

        shared_code = (
            f"{import_block}\n\n"
            f"from .base import {base_name}\n\n"
            + "\n\n".join(
                ast.unparse(node)
                for node in shared_nodes
            )
        )

        shared_path = models_dir / "shared.py"

        if write_generated_file(shared_path, shared_code):
            generated_files.append(shared_path.name)
        else:
            skipped_files.append(shared_path.name)

    for node, table_name in models:

        module_name = module_names[node.name]

        model_imports = []

        if import_block:
            model_imports.append(import_block)

        model_imports.append(
            f"from .base import {base_name}"
        )

        for base in node.bases:

            if isinstance(base, ast.Name) and base.id in class_names:

                parent_module = module_names[base.id]

                model_imports.append(
                    f"from .{parent_module} import {base.id}"
                )

        if shared_names:

            model_imports.append(
                f"from .shared import {', '.join(shared_names)}"
            )

        model_code = (
            "\n\n".join(model_imports)
            + "\n\n\n"
            + ast.unparse(node)
        )

        model_path = models_dir / f"{module_name}.py"

        if write_generated_file(model_path, model_code):
            generated_files.append(model_path.name)
        else:
            skipped_files.append(model_path.name)

    init_imports = []

    for node, table_name in models:

        module_name = module_names[node.name]

        init_imports.append(
            f"from .{module_name} import {node.name}"
        )

    init_code = "\n".join(init_imports)

    init_path = models_dir / "__init__.py"

    # Always refresh package exports so new DB tables appear in imports,
    # while hand-written model modules themselves remain untouched.
    write_generated_file(
        init_path,
        init_code,
        force=True,
    )
    generated_files.append(init_path.name)

    old_files = []

    if manifest_file.exists():

        old_files = json.loads(
            manifest_file.read_text(encoding="utf-8")
        )

    for old_file in old_files:

        old_path_name = Path(old_file)

        if old_path_name.name != old_file:
            continue

        if old_file not in generated_files:

            old_path = models_dir / old_file

            if old_path.is_file():

                existing = old_path.read_text(
                    encoding="utf-8"
                )

                if existing.startswith(MARKER):
                    old_path.unlink()

    write_manifest(
        manifest_file,
        generated_files,
    )

    print(
        f"Successfully generated {len(generated_files)} file(s) "
        f"from {len(models)} table(s)."
    )

    if skipped_files:
        print(
            f"Preserved {len(skipped_files)} hand-written file(s)."
        )

    print(
        f"Output directory: {models_dir.resolve()}"
    )

    for node, table_name in models:

        module_file = f"{module_names[node.name]}.py"
        status = (
            "hand-written"
            if module_file in skipped_files
            else "generated"
        )
        print(
            f"  - {table_name} -> {module_file} ({status})"
        )


if __name__ == "__main__":

    try:
        main()

    except (RuntimeError, SQLAlchemyError) as error:

        print(
            f"\nError: {error}",
            file=sys.stderr,
        )

        sys.exit(1)
