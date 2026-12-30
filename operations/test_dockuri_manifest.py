# SPDX-License-Identifier: Apache-2.0
"""Conformance and live read-only invocation tests for operations/dockuri.json."""

from __future__ import annotations

import importlib
import inspect
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OPS_DIR = ROOT / "operations"
MANIFEST_PATH = OPS_DIR / "dockuri.json"
SECRET_PATTERN = re.compile(
    r"(?:"
    + "gh"
    + r"p_|"
    + "github_"
    + r"pat_|"
    + "sk"
    + r"-[A-Za-z0-9_-]{12,}|"
    + "AK"
    + r"IA[0-9A-Z]{16}|"
    + "PRIV"
    + r"ATE KEY|"
    + r"bearer\s+[A-Za-z0-9._-]{16,})",
    re.IGNORECASE,
)


def _load_strict(path: Path) -> dict:
    def unique_object(pairs: list[tuple[str, object]]) -> dict:
        result: dict = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON key: {key}")
            result[key] = value
        return result

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


class GoalDockuriManifestTests(unittest.TestCase):
    def test_manifest_is_closed_read_only_and_secret_free(self) -> None:
        raw_text = MANIFEST_PATH.read_text(encoding="utf-8")
        self.assertIsNone(SECRET_PATTERN.search(raw_text))

        manifest = _load_strict(MANIFEST_PATH)
        self.assertEqual(manifest["schema"], "wellmanifest.dockuri/manifest/v1")
        self.assertEqual(manifest["app"], "wellmanifest-goal")
        self.assertEqual(manifest["repository"], "https://github.com/wellmanifest/goal")
        self.assertEqual(manifest["authority"], "catalog_only_no_execution_grant")
        self.assertIs(manifest["grants_execution_authority"], False)

        ops = manifest["operations"]
        self.assertEqual(len(ops), 4)
        self.assertEqual(len({op["id"] for op in ops}), 4)
        self.assertEqual(len({op["uri"] for op in ops}), 4)

        for op in ops:
            self.assertTrue(op["uri"].startswith("proc://wellmanifest-goal/"))
            self.assertTrue(op["uri"].endswith("/v1"))
            self.assertTrue(op["effects"])
            self.assertTrue(set(op["effects"]).issubset({"pure", "read"}))
            self.assertEqual(op["inputSchema"]["type"], "object")
            self.assertIs(op["inputSchema"]["additionalProperties"], False)

    def test_all_four_runtime_refs_resolve_match_signatures_and_invoke(self) -> None:
        if str(OPS_DIR) not in sys.path:
            sys.path.insert(0, str(OPS_DIR))
        manifest = _load_strict(MANIFEST_PATH)
        resolved: dict[str, object] = {}
        for op in manifest["operations"]:
            rel_path, symbol = op["runtimeRef"].split(":", 1)
            self.assertTrue(rel_path.startswith("operations/"), rel_path)
            mod_name = rel_path.removeprefix("operations/").removesuffix(".py")
            module = importlib.import_module(mod_name)
            target = getattr(module, symbol, None)
            self.assertTrue(callable(target), f"{op['runtimeRef']} is not callable")
            params = set(inspect.signature(target).parameters)
            self.assertTrue(set(op["inputSchema"]["required"]).issubset(params))
            self.assertTrue(set(op["inputSchema"]["properties"]).issubset(params))
            resolved[op["id"]] = target

        self.assertEqual(resolved["goal_canonical"]({"b": 2, "a": 1}), '{"a":1,"b":2}')
        catalog, catalog_digest = resolved["goal_read_json"](
            ROOT / "docs" / "standard" / "catalog.json"
        )
        schema, _ = resolved["goal_read_json"](ROOT / "models" / "catalog.schema.json")
        self.assertIsInstance(catalog, dict)
        self.assertEqual(len(catalog_digest), 64)
        self.assertIsNone(resolved["goal_check_shape"](catalog, schema, schema))
        self.assertIsNone(resolved["goal_validate"](catalog, schema))

        read_schema = next(
            op["outputSchema"] for op in manifest["operations"] if op["id"] == "goal_read_json"
        )
        self.assertEqual(read_schema.get("type"), "array")
        self.assertEqual(read_schema.get("minItems"), 2)
        self.assertEqual(read_schema.get("maxItems"), 2)
        for op in manifest["operations"]:
            self._assert_closed_output_schema(op["outputSchema"], op["id"])

    def _assert_closed_output_schema(self, schema: dict, context: str) -> None:
        self.assertIsInstance(schema, dict, context)
        if "const" in schema or "enum" in schema:
            return
        if "anyOf" in schema:
            self.assertTrue(schema["anyOf"], f"{context}: empty anyOf")
            for idx, branch in enumerate(schema["anyOf"]):
                self._assert_closed_output_schema(branch, f"{context}.anyOf[{idx}]")
            return
        if "oneOf" in schema:
            self.assertTrue(schema["oneOf"], f"{context}: empty oneOf")
            for idx, branch in enumerate(schema["oneOf"]):
                self._assert_closed_output_schema(branch, f"{context}.oneOf[{idx}]")
            return
        schema_type = schema.get("type")
        if isinstance(schema_type, list):
            self.assertTrue(schema_type, f"{context}: empty type list")
            allowed = {"string", "integer", "number", "boolean", "array", "object", "null"}
            self.assertTrue(set(schema_type).issubset(allowed), context)
            return
        if schema_type == "object":
            additional = schema.get("additionalProperties")
            if additional is False:
                self.assertIsInstance(schema.get("properties"), dict, context)
                return
            self.assertIsInstance(
                additional, dict, f"{context}: object outputSchema must be closed"
            )
            self.assertTrue(
                any(k in additional for k in ("type", "const", "enum", "anyOf", "oneOf")),
                f"{context}: additionalProperties must declare an explicit type or combinator",
            )
            self._assert_closed_output_schema(additional, f"{context}.additionalProperties")
        elif schema_type == "array":
            items = schema.get("items")
            self.assertIsInstance(items, dict, f"{context}: array items required")
            self._assert_closed_output_schema(items, f"{context}.items")
        else:
            self.assertIn(schema_type, {"string", "integer", "number", "boolean", "null"}, context)


if __name__ == "__main__":
    unittest.main()
