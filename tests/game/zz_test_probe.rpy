# Test probe (never shipped). Copied next to one or both mods by the game tests;
# it checks whichever of the two mods is installed.
# Starts a new game straight away, checks the mods against the real 0.35 script from
# inside Ren'Py without drawing anything, writes zz_test_result.json to the game folder and quits.

init 999 python:
    config.label_overrides["splashscreen"] = "zz_probe_start"

    import json as _zj
    import os as _zo

    class ZzItem(object):
        def __init__(self, caption):
            self.caption = caption
            self.action = None
            self.chosen = False
            self.args = ()
            self.kwargs = {}

    def zz_all_nodes():
        """Every statement node reachable from the labels (next links and blocks)."""
        seen = {}
        todo = list(renpy.game.script.namemap.values())
        while todo:
            n = todo.pop()
            if n is None or id(n) in seen:
                continue
            seen[id(n)] = n
            todo.append(getattr(n, "next", None))
            todo.extend(getattr(n, "block", None) or [])
            for item in getattr(n, "items", None) or []:
                if isinstance(item, tuple) and len(item) >= 3 and item[2]:
                    todo.extend(item[2])
            for entry in getattr(n, "entries", None) or []:
                if isinstance(entry, tuple) and len(entry) >= 2 and isinstance(entry[1], list):
                    todo.extend(entry[1])
        return list(seen.values())

    def zz_probe():
        res = {"errors": []}
        res["has_wtmod"] = hasattr(store, "WT_MENUS")
        if res["has_wtmod"]:
            # the game's own menus, read from the loaded script
            menus = {}
            where = {}
            for node in zz_all_nodes():
                if isinstance(node, renpy.ast.Menu) and node.filename.replace("\\", "/").rsplit("/", 1)[-1] in ("script.rpy", "script.rpyc"):
                    k = _wt_key(node.filename, node.linenumber)
                    menus[k] = [i[0] for i in node.items if i[2] is not None]
                    where[k] = (node.filename, node.linenumber)
            res["menus_total"] = len(menus)
            res["data_menus"] = len(WT_MENUS)
            res["data_version"] = WT_STATUS["version"]
            res["load"] = WT_STATUS["load"]
            res["keys_not_menus"] = sorted(k for k in WT_MENUS if k not in menus)
            res["caption_mismatch"] = sorted(
                k for k, m in WT_MENUS.items()
                if k in menus and [c["cap"] for c in m["c"]] != menus[k]
            )
            res["menus_without_data"] = len([k for k in menus if k not in WT_MENUS])
            # every hint and detail text renders, and finds its menu by line
            orig = store._wt_current_line
            found = 0
            for k, m in WT_MENUS.items():
                # the position the game itself reports for this menu
                pos = where.get(k, ("script.rpyc", -1))
                store._wt_current_line = (lambda pos=pos: pos)
                items = [ZzItem(renpy.substitute(c["cap"])) for c in m["c"]]
                data = wt_menu_data(items)
                if data and len(data) == len(items) and all(data):
                    found += 1
                for d, it in zip(data or [], items):
                    wt_line(d)
                    wt_detail(d, it.caption)
                    if d and d.get("cond"):
                        wt_requirement(d["cond"])
            store._wt_current_line = orig
            res["menus_found_by_line"] = found
            res["wt_errors"] = sorted(_wt_logged)
        res["has_cheat"] = hasattr(store, "PTC_STATS")
        if res["has_cheat"]:
            # cheat mod: variables present, clamping, power recharge
            res["cheat_stats"] = [v for v, _l, _h in PTC_STATS if ptc_has(v)]
            res["cheat_rels"] = [v for v, _t in PTC_RELS if ptc_has(v)]
            ptc_set("rosie_rel", 150, 1, 100)
            res["clamp_high"] = store.rosie_rel
            ptc_set("per", -5)
            res["clamp_low"] = store.per
            store.richard_power = False
            store.ptc_instant_power = True
            _ptc_recharge()
            res["power_recharged"] = store.richard_power
            store.ptc_instant_power = False
            store.richard_power = False
            _ptc_recharge()
            res["power_normal_stays_used"] = (store.richard_power is False)
            res["cheat_errors"] = sorted(_ptc_logged)
        return res

    def zz_write(res):
        with open(_zo.path.join(config.basedir, "zz_test_result.json"), "w") as f:
            _zj.dump(res, f, indent=1, sort_keys=True)

label zz_probe_start:
    python:
        try:
            zz_res = zz_probe()
        except Exception as e:
            import traceback
            zz_res = {"errors": [traceback.format_exc()]}
    # no display in tests (nothing may open a window): screens are checked by lint,
    # and their texts by the calls above
    python:
        zz_res["screens"] = sorted(s for s in ("choice", "ptc_menu", "ptc_button", "ptc_row") if renpy.has_screen(s))
        zz_write(zz_res)
    $ renpy.quit()
