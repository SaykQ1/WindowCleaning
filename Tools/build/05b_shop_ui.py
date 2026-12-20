"""WBP_Shop graph: refresh labels every tick while open, Buy buttons -> character RPCs, Close.
Runs after 05_character.py (calls its ShopToolLabel / ShopUpgradeLabel / ServerBuy* / CloseShop)."""
import unreal; WC_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")   # project folder on THIS machine (any drive / path)
exec(open(WC_ROOT + "/Tools/build/bpkit.py", encoding="utf-8").read())
KML = "KismetMathLibrary"
shop = "/Game/WindowCleaning/UI/WBP_Shop"
CH, GSC = "BP_CleanerCharacter_C", "BP_CleaningGameState_C"
TOOLS = [f"Tool{i}" for i in range(len(unreal.DataTableFunctionLibrary.get_data_table_row_names(
    unreal.load_asset("/Game/WindowCleaning/Data/DT_Tools"))))]      # one shop row per DT_Tools row (04_state_hud)
UPS = [("UpTrolley", "Trolley"), ("UpWinch", "Winch"), ("UpPush", "Push"), ("UpLift", "Lift")]
eg = "EventGraph"
clear_graph(shop, eg)


def owner_char(g):
    return g.node("cast", {"target_class": "BP_CleanerCharacter"}, {"Object": R(g.call("UserWidget", "GetOwningPlayerPawn"))}, "cast")


g = G(shop, eg)
# Tick -> refresh every row + money
tick = g.event("Tick")
ch = owner_char(g)
chr_ = (ch, "AsBP Cleaner Character")
steps = []
for i, r in enumerate(TOOLS):
    lab = g.call(CH, "ShopToolLabel", target=chr_, Index=i)
    st = g.call("TextBlock", "SetText", target=R(g.get(f"Txt_{r}"), f"Txt_{r}"),
                InText=R(g.call("KismetTextLibrary", "Conv_StringToText", InString=(lab, "Label"))))
    steps += [lab, st]
for r, row in UPS:
    lab = g.call(CH, "ShopUpgradeLabel", target=chr_, Row=row)
    st = g.call("TextBlock", "SetText", target=R(g.get(f"Txt_{r}"), f"Txt_{r}"),
                InText=R(g.call("KismetTextLibrary", "Conv_StringToText", InString=(lab, "Label"))))
    steps += [lab, st]
gsc = g.node("cast", {"target_class": "BP_CleaningGameState"}, {"Object": R(g.call("GameplayStatics", "GetGameState"))}, "cast")
gsr = (gsc, "AsBP Cleaning Game State")
gm = lambda m: (g.node("member_get", {"member": m, "class": GSC}, {"self": gsr}, "mg"), m)
# grouped like the HUD money line ("$87.219" in Turkish): the shop used to print "$87219"
grouped = R(g.call("KismetTextLibrary", "Conv_TextToString", InText=R(g.call("KismetTextLibrary", "Conv_IntToText",
            Value=R(g.call(KML, "Round", A=gm("Money"))), bAlwaysSign="false", bUseGrouping="true",
            MinimumIntegralDigits=1, MaximumIntegralDigits=324))))
mstr = g.call("KismetStringLibrary", "Concat_StrStr", A="Team money: $", B=grouped)
mset = g.call("TextBlock", "SetText", target=R(g.get("MoneyText"), "MoneyText"),
              InText=R(g.call("KismetTextLibrary", "Conv_StringToText", InString=R(mstr))))
# a Buy button is only enabled when the purchase would go through (the server checks the same): later tool than the
# equipped one, its zone reached, affordable / upgrade not maxed and affordable. Disabled = the skin's grey style.
psc = g.node("cast", {"target_class": "BP_CleanerPlayerState"},
             {"Object": (g.node("member_get", {"member": "PlayerState", "class": "Pawn"}, {"self": chr_}, "mg"), "PlayerState")}, "cast")
psr = (psc, "AsBP Cleaner Player State")
cur = (g.node("member_get", {"member": "ToolIndex", "class": "BP_CleanerPlayerState_C"}, {"self": psr}, "mg"), "ToolIndex")
AND = lambda a, b: R(g.call(KML, "BooleanAND", A=a, B=b))
ens = []
for i, r in enumerate(TOOLS):
    ti = g.call("BP_ShopLib_C", "ToolInfo", Index=i)
    ok = AND(AND(R(g.call(KML, "Greater_IntInt", A=i, B=cur)), R(g.call(KML, "LessEqual_IntInt", A=(ti, "UnlockZone"), B=gm("GoalZone")))),
             R(g.call(KML, "GreaterEqual_DoubleDouble", A=gm("Money"), B=(ti, "Price"))))
    ens += [ti, g.call("Widget", "SetIsEnabled", target=R(g.get(f"Btn_{r}"), f"Btn_{r}"), bInIsEnabled=ok)]
for r, row in UPS:
    ul = g.call(CH, "UpgradeLevel", target=chr_, Row=row)
    ui = g.call("BP_ShopLib_C", "UpgradeInfo", RowName=row, Level=(ul, "Level"))
    ok = AND(R(g.call(KML, "Not_PreBool", A=(ui, "bMaxed"))), R(g.call(KML, "GreaterEqual_DoubleDouble", A=gm("Money"), B=(ui, "NextPrice"))))
    ens += [ul, ui, g.call("Widget", "SetIsEnabled", target=R(g.get(f"Btn_{r}"), f"Btn_{r}"), bInIsEnabled=ok)]
g.exec_((tick, "then"), (ch, "execute"))
g.exec_((ch, "then"), *steps, (gsc, "execute"))
g.exec_((gsc, "then"), mset, (psc, "execute"))
g.exec_((psc, "then"), *ens)
g.flush()

# Buy / Close buttons
binds = [(f"Btn_{r}", ("ServerBuyTool", {"Index": i})) for i, r in enumerate(TOOLS)]
binds += [(f"Btn_{r}", ("ServerBuyUpgrade", {"Row": row})) for r, row in UPS]
binds += [("Btn_Close", ("CloseShop", {}))]
for n, (btn, (fn, args)) in enumerate(binds):
    ev = BS.create_component_bound_event(shop, eg, btn, "OnClicked", 0, 900 + n * 160)
    assert ev, f"bind {btn}"
    g = G(shop, eg)
    ch = owner_char(g)
    call = g.call(CH, fn, target=(ch, "AsBP Cleaner Character"), **args)
    g.exec_((ev, "then"), (ch, "execute"))
    g.exec_((ch, "then"), call)
    g.flush(layout=False)
print("shop ui", compile_bp(shop)); EAL.save_asset(shop)
