"""StrictDoc project configuration.

Run from the repository root:  strictdoc export . --output-dir build/spec
"""

from strictdoc.core.project_config import ProjectConfig


def create_config() -> ProjectConfig:
    return ProjectConfig(
        project_title="Project Specification",
        project_features=[
            "TABLE_SCREEN",
            "TRACEABILITY_SCREEN",
            "DEEP_TRACEABILITY_SCREEN",
            "SEARCH",
            "REQUIREMENT_TO_SOURCE_TRACEABILITY",
            "TRACEABILITY_MATRIX_SCREEN",
            "PROJECT_STATISTICS_SCREEN",
        ],
        # Only this folder contains .sdoc documents.
        include_doc_paths=["requirements/**"],
        # STACK-SPECIFIC: where implementation and tests live.
        include_source_paths=["src/**", "tests/**"],
    )
