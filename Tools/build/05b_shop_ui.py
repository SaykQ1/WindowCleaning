"""WBP_Shop graph: refresh labels every tick while open, Buy buttons -> character RPCs, Close.
Runs after 05_character.py (calls its ShopToolLabel / ShopUpgradeLabel / ServerBuy* / CloseShop)."""
import unreal; WC_ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).rstrip("/")   # project folder on THIS machine (any drive / path)
exec(open(WC_ROOT + "/Tools/build/bpkit.py", encoding="utf-8").read())
KML = "KismetMathLibrary"
shop = "/Game/WindowCleaning/UI/WBP_Shop"
CH, GSC = "BP_CleanerCharacter_C", "BP_CleaningGameState_C"
TOOLS = [f"Tool{i}" for i in range(5)]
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
mon = g.node("member_get", {"member": "Money", "class": GSC}, {"self": (gsc, "AsBP Cleaning Game State")}, "mg")
mstr = g.call("KismetStringLibrary", "Concat_StrStr", A="Team money: $",
              B=R(g.call("KismetStringLibrary", "Conv_IntToString", InInt=R(g.call(KML, "Round", A=(mon, "Money"))))))
mset = g.call("TextBlock", "SetText", target=R(g.get("MoneyText"), "MoneyText"),
              InText=R(g.call("KismetTextLibrary", "Conv_StringToText", InString=R(mstr))))
g.exec_((tick, "then"), (ch, "execute"))
g.exec_((ch, "then"), *steps, (gsc, "execute"))
g.exec_((gsc, "then"), mset)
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
