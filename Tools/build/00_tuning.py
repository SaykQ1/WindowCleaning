import unreal; WC_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")   # project folder on THIS machine (any drive / path)
exec(open(WC_ROOT + "/Tools/build/bpkit.py", encoding="utf-8").read())
exec(open(WC_ROOT + "/Tools/build/tuning.py", encoding="utf-8").read())

# data class: one variable per tuning field, grouped by category in the details panel
ensure_bp(TUNING_BP, unreal.PrimaryDataAsset)
for group in TUNING.values():
    for name, default, comment in group:
        var(TUNING_BP, name, "float", str(default), editable=True) if not BS.variable_exists(TUNING_BP, name) else None
        cat, tip = comment.split("|", 1)
        unreal.BlueprintEditorLibrary.set_blueprint_variable_category(unreal.load_asset(TUNING_BP), name, unreal.Text(cat))
print("tuning class", compile_bp(TUNING_BP))
EAL.save_asset(TUNING_BP)

# the single instance designers edit; created once, never reset by re-runs
if not EAL.does_asset_exist(TUNING_DA):
    f = unreal.DataAssetFactory()
    f.set_editor_property("data_asset_class", unreal.load_class(None, f"{TUNING_BP}.{TUNING_CLS}"))
    folder, name = TUNING_DA.rsplit("/", 1)
    da = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, None, f)
    print("created", da)
    EAL.save_asset(TUNING_DA)
da = unreal.load_asset(TUNING_DA)
print({n: da.get_editor_property(n) for g in TUNING.values() for n, _d, _c in g})
