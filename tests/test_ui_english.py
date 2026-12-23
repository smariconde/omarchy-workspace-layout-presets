from pathlib import Path
import unittest


class UserInterfaceLanguageTests(unittest.TestCase):
    def test_bar_uses_the_theme_icon_font_and_optical_indicator_width(self) -> None:
        source = (Path(__file__).resolve().parent.parent / "BarWidget.qml").read_text(encoding="utf-8")

        self.assertIn("BarIconButton {", source)
        self.assertIn('text: "\\udb81\\udd6e"', source)
        self.assertIn("openPanelIndicatorWidth: button.glyphPaintedWidth", source)
        self.assertNotIn('fontFamily: "omarchy"', source)

    def test_plugin_qml_has_no_known_spanish_user_facing_labels(self) -> None:
        root = Path(__file__).resolve().parent.parent
        qml_files = [root / "Panel.qml", root / "BarWidget.qml", *sorted((root / "qml").glob("*.qml"))]
        source = "\n".join(path.read_text(encoding="utf-8") for path in qml_files)
        for forbidden in ("Confirmar", "Guardar", "Borrar", "Eliminar", "Cancelar"):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, source)

    def test_popup_colors_use_the_omarchy_singleton_explicitly(self) -> None:
        root = Path(__file__).resolve().parent.parent
        for name in ("Panel.qml", "qml/LayoutMap.qml", "qml/RestorePreview.qml"):
            with self.subTest(name=name):
                source = (root / name).read_text(encoding="utf-8")
                self.assertIn("import qs.Commons as Commons", source)
                self.assertNotRegex(source, r"(?<!Commons\.)\bColor\.")

    def test_preset_actions_yield_to_review_and_confirmation(self) -> None:
        root = Path(__file__).resolve().parent.parent
        panel = (root / "Panel.qml").read_text(encoding="utf-8")
        preview = (root / "qml/RestorePreview.qml").read_text(encoding="utf-8")
        self.assertIn("visible: !root.captureReview && root.profiles.length > 0", panel)
        self.assertIn("visible: root.selectedProfileData !== null && !root.confirmDelete && !root.planData", panel)
        self.assertIn("onCancelled: root.planData = null", panel)
        self.assertIn("onClicked: root.cancelled()", preview)

    def test_main_panel_exposes_only_the_three_primary_actions(self) -> None:
        source = (Path(__file__).resolve().parent.parent / "Panel.qml").read_text(encoding="utf-8")
        self.assertIn('text: "Save"', source)
        self.assertIn('text: "Restore…"', source)
        self.assertIn('text: "Delete"', source)
        for hidden_action in ('View details', 'Preview restore', 'Rename'):
            self.assertNotIn(hidden_action, source)

    def test_restore_preview_is_the_only_restore_confirmation(self) -> None:
        root = Path(__file__).resolve().parent.parent
        panel = (root / "Panel.qml").read_text(encoding="utf-8")
        preview = (root / "qml" / "RestorePreview.qml").read_text(encoding="utf-8")

        self.assertIn('text: "Restore"', preview)
        self.assertIn("onRestoreRequested: root.runAction(", panel)
        self.assertNotIn("Restore here", panel + preview)
        self.assertNotIn("confirmRestore", panel)

    def test_restore_refreshes_bridge_evidence_before_calling_layoutctl(self) -> None:
        root = Path(__file__).resolve().parent.parent
        client = (root / "qml" / "LayoutctlClient.qml").read_text(encoding="utf-8")
        probe = (root / "qml" / "BridgeProbe.qml").read_text(encoding="utf-8")

        self.assertIn("if (!bridgeProbe.start())", client)
        restore_call = 'process.command = [root.backendExecutable, "restore", planId]'
        self.assertIn(restore_call, client)
        self.assertLess(client.index("if (!bridgeProbe.start())"), client.index(restore_call))
        self.assertIn('["hyprctl", "-j", "activeworkspace"]', probe)
        self.assertIn('"hl.dsp.focus({ workspace = " + workspace.id + " })"', probe)
        self.assertIn('"record",', probe)
        self.assertNotIn("sh -c", probe)

    def test_expired_preview_requires_a_fresh_use_action(self) -> None:
        source = (Path(__file__).resolve().parent.parent / "qml" / "RestorePreview.qml").read_text(encoding="utf-8")
        self.assertIn('"Preview expired. Open it again."', source)
        self.assertIn("!root.expired", source)

    def test_profile_details_hide_implementation_metadata(self) -> None:
        source = (Path(__file__).resolve().parent.parent / "Panel.qml").read_text(encoding="utf-8")

        self.assertNotIn('"Apps in this preset"', source)
        self.assertLess(source.index("id: detailsSurface"), source.index('text: "Restore…"'))
        self.assertNotIn('root.selectedProfileData.layoutConfidence', source)
        self.assertNotIn('root.selectedProfileData.source.workspace.name', source)
        self.assertNotIn('root.selectedProfileData.source.monitor.connector', source)
        self.assertNotIn('metadata.categories.join', source)
        self.assertNotIn('modelData.placement', source)

    def test_restore_preview_shows_only_actionable_summary(self) -> None:
        source = (Path(__file__).resolve().parent.parent / "qml" / "RestorePreview.qml").read_text(encoding="utf-8")

        self.assertIn('"Opens " + root.plan.summary.launch', source)
        self.assertIn('" in workspace " + root.plan.target.workspace.name', source)
        self.assertIn('return "Window positions may vary."', source)
        self.assertNotIn('root.plan.layoutMode', source)
        self.assertNotIn('root.plan.target.monitor.connector', source)
        self.assertNotIn('root.plan.warnings[0].message', source)

    def test_the_layout_sketch_sits_beside_the_application_names(self) -> None:
        source = (Path(__file__).resolve().parent.parent / "Panel.qml").read_text(encoding="utf-8")

        self.assertIn("Plugin.LayoutMap { id: layoutMap", source)
        self.assertIn("layout: root.selectedProfileLayout", source)
        self.assertIn("root.selectedProfileLayout = response.data.layout", source)
        details = source.index("id: detailsSurface")
        self.assertLess(details, source.index("Plugin.LayoutMap"))
        self.assertLess(source.index("Plugin.LayoutMap"), source.index('text: "Restore…"'))

    def test_the_layout_sketch_shows_shape_only_and_never_numbers_or_app_names(self) -> None:
        source = (Path(__file__).resolve().parent.parent / "qml" / "LayoutMap.qml").read_text(encoding="utf-8")

        self.assertNotIn("%", source)
        for identity in ("wmClass", "displayName", "desktopId", "metadata", "ordinal"):
            with self.subTest(identity=identity):
                self.assertNotIn(identity, source)
        # The only words on the sketch warn that the shape was never measured.
        self.assertEqual(source.count("text:"), 1)
        self.assertIn('text: "Approximate layout."', source)

    def test_the_layout_sketch_reads_its_own_mode_not_stored_profile_metadata(self) -> None:
        root = Path(__file__).resolve().parent.parent
        panel = (root / "Panel.qml").read_text(encoding="utf-8")
        sketch = (root / "qml" / "LayoutMap.qml").read_text(encoding="utf-8")

        self.assertIn('layout.mode === "approximate"', sketch)
        self.assertNotIn("layoutConfidence", sketch + panel)
        # Rectangles arrive resolved; the sketch must not replay the split tree.
        for geometry_source in (".splits", ".anchor", '"ratio"', "direction"):
            with self.subTest(geometry_source=geometry_source):
                self.assertNotIn(geometry_source, sketch)

    def test_backend_codes_are_translated_to_plain_language(self) -> None:
        source = (Path(__file__).resolve().parent.parent / "Panel.qml").read_text(encoding="utf-8")

        self.assertIn('case "workspace_not_empty": return "This workspace must be empty."', source)
        self.assertIn('case "replay_error": return "Couldn\'t restore this preset."', source)
        self.assertNotIn('response.error.message', source)
        self.assertNotIn('response.blocked[0].message', source)

    def test_old_technical_explanations_are_not_user_facing(self) -> None:
        root = Path(__file__).resolve().parent.parent
        source = (root / "Panel.qml").read_text(encoding="utf-8")
        source += (root / "qml" / "RestorePreview.qml").read_text(encoding="utf-8")

        for old_text in (
            'text: "For the active workspace"',
            'text: "Save and restore only in the active, empty workspace."',
            'text: "Restore preview"',
            '"Tiled: "',
            '" · Floating: "',
            '"Verifying compatibility…"',
            'label: "Choose launcher…"',
            'emptyText: "No matching launcher"',
            'text: "Identify browser windows"',
        ):
            with self.subTest(old_text=old_text):
                self.assertNotIn(old_text, source)

    def test_process_results_are_deferred_until_the_client_is_idle(self) -> None:
        source = (Path(__file__).resolve().parent.parent / "qml" / "LayoutctlClient.qml").read_text(encoding="utf-8")
        self.assertIn("Qt.callLater(function()", source)
        self.assertLess(source.index("Qt.callLater(function()"), source.rindex("root.commandFinished(operation"))

    def test_successful_delete_clears_the_removed_selection(self) -> None:
        source = (Path(__file__).resolve().parent.parent / "Panel.qml").read_text(encoding="utf-8")
        delete_success = source.index('if (operation === "profile-delete")')
        refresh = source.index("root.refresh(true)", delete_success)
        self.assertLess(delete_success, refresh)
        self.assertIn("root.clearSelection()", source[delete_success:refresh])

    def test_background_reads_are_quiet_and_keep_the_name_field_available(self) -> None:
        panel = (Path(__file__).resolve().parent.parent / "Panel.qml").read_text(encoding="utf-8")
        refresh = panel.split("function refresh(", 1)[1].split("function clearSelection", 1)[0]
        self.assertNotIn("Loading preset", panel)
        self.assertNotIn("Please wait", refresh)
        self.assertIn('if (!preserveFeedback) setStatus("neutral", "")', refresh)
        self.assertIn('client.pendingOperation === "profile-list"', panel)
        self.assertIn("if (saveButton.enabled) saveButton.clicked()", panel)
        self.assertIn("Couldn't load presets.", panel)

    def test_each_panel_instance_refreshes_and_reconciles_when_opened(self) -> None:
        source = (Path(__file__).resolve().parent.parent / "Panel.qml").read_text(encoding="utf-8")
        self.assertIn("onOpenedChanged: if (opened) refresh(false)", source)
        self.assertIn("listed.indexOf(root.selectedProfile) < 0", source)
        self.assertLess(source.index("function clearSelection()"), source.index("function choose(profileId)"))

    def test_panel_size_is_content_driven_and_scrolls_when_needed(self) -> None:
        source = (Path(__file__).resolve().parent.parent / "Panel.qml").read_text(encoding="utf-8")
        self.assertNotIn("panelHeight", source)
        self.assertIn("fittedContentHeight(contentColumn.implicitHeight", source)
        self.assertIn("contentHeight: contentColumn.implicitHeight", source)
        self.assertIn("interactive: contentHeight > height", source)

    def test_ui_surfaces_use_adaptive_content_heights(self) -> None:
        root = Path(__file__).resolve().parent.parent
        panel = (root / "Panel.qml").read_text(encoding="utf-8")
        preview = (root / "qml" / "RestorePreview.qml").read_text(encoding="utf-8")

        self.assertIn("readonly property int visibleProfileRows: Math.min(5, profiles.length)", panel)
        self.assertIn("implicitHeight: reviewColumn.implicitHeight", panel)
        self.assertIn("implicitHeight: detailsColumn.implicitHeight", panel)
        self.assertIn("implicitHeight: previewColumn.implicitHeight", preview)
        self.assertNotIn("Style.space(116)", panel + preview)
        self.assertNotIn("Style.space(122)", panel + preview)

    def test_panel_keyboard_focus_and_actions_are_explicit(self) -> None:
        root = Path(__file__).resolve().parent.parent
        panel = (root / "Panel.qml").read_text(encoding="utf-8")
        preview = (root / "qml" / "RestorePreview.qml").read_text(encoding="utf-8")

        self.assertIn("focusTarget: captureName.enabled ? captureName : panelFocusScope", panel)
        self.assertIn("Keys.onEscapePressed: popup.close()", panel)
        self.assertGreaterEqual((panel + preview).count("focusable: true"), 9)
        self.assertIn('text: "Cancel"', panel)

    def test_dynamic_ui_text_is_plain_and_long_ids_are_bounded(self) -> None:
        root = Path(__file__).resolve().parent.parent
        panel = (root / "Panel.qml").read_text(encoding="utf-8")
        preview = (root / "qml" / "RestorePreview.qml").read_text(encoding="utf-8")

        self.assertIn("tooltipText: modelData", panel)
        self.assertIn("text: modelData; textFormat: Text.PlainText", panel)
        self.assertIn("elide: Text.ElideRight", panel)
        self.assertIn("textFormat: Text.PlainText", preview)
        self.assertIn("previewTitle.truncated", preview)

    def test_feedback_uses_semantic_state_and_survives_refresh(self) -> None:
        source = (Path(__file__).resolve().parent.parent / "Panel.qml").read_text(encoding="utf-8")

        self.assertIn('property string statusKind: "neutral"', source)
        self.assertIn('root.setStatus("success", "Preset saved.")', source)
        self.assertIn("root.refresh(true)", source)
        self.assertNotIn('statusText.indexOf("Couldn\'t")', source)
        self.assertNotIn('statusText.indexOf("must be")', source)

    def test_lists_are_padded_and_scroll_after_their_visible_limits(self) -> None:
        source = (Path(__file__).resolve().parent.parent / "Panel.qml").read_text(encoding="utf-8")

        self.assertIn("padding: Style.spacing.md", source)
        self.assertIn("readonly property int visibleProfileRows: Math.min(5, profiles.length)", source)
        self.assertIn("readonly property int visibleDetailRows: Math.min(5, selectedProfileDetails.length)", source)
        self.assertGreaterEqual(source.count("ScrollBar.vertical: ScrollBar"), 3)

    def test_ambiguous_webapps_use_the_omarchy_dropdown_and_explicit_commit(self) -> None:
        root = Path(__file__).resolve().parent.parent
        panel = (root / "Panel.qml").read_text(encoding="utf-8")
        client = (root / "qml" / "LayoutctlClient.qml").read_text(encoding="utf-8")

        self.assertIn("Ui.SearchableDropdown", panel)
        self.assertIn('text: "Choose an app"', panel)
        self.assertIn('text: "Save preset"', panel)
        self.assertIn('["capture", "prepare", name]', client)
        self.assertIn('["capture", "commit", captureId, JSON.stringify(assignments)]', client)
