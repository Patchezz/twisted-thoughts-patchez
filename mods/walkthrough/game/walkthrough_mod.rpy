################################################################################
## Twisted Thoughts - Walkthrough Mod (for game version 0.35)
##
## Original mod (game version 0.3) by md1993. Updated for 0.35 by Patchez:
## https://github.com/Patchezz/twisted-thoughts-patchez
##
## Shows under every choice:
##   * immediate effects (stats / relationships / mind-control power use)
##   * later consequences (story flags it sets, paths it opens or closes off)
##   * for locked (grey) choices: what is required and your current value
## Hover/focus a choice for the full detail panel on the right.
##
## Install: put walkthrough_mod.rpy + walkthrough_data.json in the game/ folder.
## Uninstall: delete both files (and walkthrough_mod.rpyc). Saves are unaffected.
## Fails soft: if anything here breaks on a newer game version, the hints switch
## themselves off for that menu and a "WTMOD:" line is written to log.txt.
## Turn the whole mod off in game with the "Walkthrough: ON/OFF" button.
################################################################################

init offset = 50

default persistent.wt_enabled = True
default persistent.wt_details = True

init python:
    import json as _wt_json
    import re as _wt_re

    WT_STATUS = {"load": "ok", "last": "", "version": ""}
    WT_DATA_FOR = "0.35"
    _wt_logged = set()

    def _wt_log(msg):
        if msg in _wt_logged:
            return
        _wt_logged.add(msg)
        try:
            renpy.log("WTMOD: " + msg)
        except Exception:
            pass

    def _wt_load():
        try:
            f = renpy.open_file("walkthrough_data.json")
            try:
                raw = f.read()
            finally:
                f.close()
            if isinstance(raw, bytes):
                raw = raw.decode("utf-8")
            data = _wt_json.loads(raw)
            WT_STATUS["version"] = str(data.get("version", ""))
            return data.get("menus", {})
        except Exception as e:
            WT_STATUS["load"] = "data load failed: %r" % (e,)
            _wt_log(WT_STATUS["load"])
            return {}

    WT_MENUS = _wt_load()

    WT_NAMES = {
        "per": "Perversity", "dom": "Authority", "hard_love": "Virility",
        "max_love": "Stamina", "richard_argent": "Money", "nb_choix": "Modifiers",
        "choix_per": "Perversity pts", "choix_vig": "Virility pts",
        "choix_love": "Stamina pts", "choix_dom": "Authority pts",
        "rosie_rel": "[Rosie]", "mia_rel": "[Mia]", "joyce_rel": "[Joyce]",
        "emilie_rel": "[Emilie]", "elise_rel": "[Elise]", "kate_rel": "[Kate]",
        "leroy_rel": "[Leroy]", "mindy_rel": "[Mindy]", "natalia_rel": "[Natalia]",
        "bao_rel": "[Bao]", "anna_rel": "[Anna]", "casal_rel": "[Casal]",
        "richard_power": "Power charged",
        "mind_rosie": "[Rosie] mind level", "kate_mind": "[Kate] mind-controlled",
        "love": "Arousal", "richard_cumshot": "Your climaxes", "richard_cumshot_max": "max",
        "steve_cumshot": "[Steve] climaxes", "date_elise": "Dated [Elise]",
        "openmind_mia": "[Mia] open-minded (power)",
    }
    WT_STAT_COLORS = {"per": "#ff7bd5", "dom": "#ffb347", "hard_love": "#9fd8ff",
                      "max_love": "#9fd8ff", "richard_argent": "#ffe066"}
    WT_GOOD = "#7dff8a"
    WT_BAD = "#ff6b6b"
    WT_FLAG = "#ffd75e"
    WT_DIM = "#b9b9b9"

    def _wt_name(var):
        return WT_NAMES.get(var) or var.replace("_", " ")

    def _wt_esc(s):
        # Keep [Name] interpolation, but escape text-tag braces.
        return (s or "").replace("{", "{{")

    def _wt_key(fn, ln):
        """Data key of a statement: "script.rpy:2362" (the game runs script.rpyc)."""
        name = (fn or "").replace("\\", "/").rsplit("/", 1)[-1]
        if name.endswith(".rpyc"):
            name = name[:-1]
        return "%s:%s" % (name, ln)

    def _wt_key_line(k):
        try:
            return int(k.rsplit(":", 1)[-1])
        except Exception:
            return 0

    def _wt_current_line():
        """(filename, line) of the statement being executed, via two methods."""
        try:
            fn, ln = renpy.get_filename_line()
            if fn and ln:
                return fn.replace("\\", "/"), ln
        except Exception:
            pass
        try:
            node = renpy.game.script.lookup(renpy.game.context().current)
            return (node.filename or "").replace("\\", "/"), node.linenumber
        except Exception:
            return None, None

    _wt_cache = {"key": None, "val": None}
    _wt_capindex = {}

    def _wt_sub(label):
        try:
            return renpy.substitute(label)
        except Exception:
            return label

    def _wt_sub_raw(label):
        try:
            return renpy.substitute(label, translate=False)
        except Exception:
            return label

    def _wt_caps(k):
        """Per choice: set of caption spellings (raw French, interpolated, translated)."""
        if k not in _wt_capindex:
            _wt_capindex[k] = [{c["cap"], _wt_sub_raw(c["cap"]), _wt_sub(c["cap"])} for c in WT_MENUS[k]["c"]]
        return _wt_capindex[k]

    def _wt_find(caps, caption):
        for j, variants in enumerate(caps):
            if caption in variants:
                return j
        return -1

    def _wt_align(k, items):
        """Map each screen item to its data entry by (translated) caption; None if no overlap."""
        data = WT_MENUS[k]["c"]
        caps = _wt_caps(k)
        res = []
        hits = 0
        for pos, i in enumerate(items):
            j = _wt_find(caps, i.caption)
            if j >= 0:
                res.append(data[j])
                hits += 1
            else:
                res.append(None)
        if hits == 0 and len(items) == len(data):
            return list(data)
        return res if hits else None

    def wt_menu_data(items):
        """Per-choice data aligned with the screen's items, or None (never raises)."""
        try:
            return _wt_menu_data(items)
        except Exception as e:
            _wt_log("menu lookup failed: %r" % (e,))
            return None

    def _wt_menu_data(items):
        fn, ln = _wt_current_line()
        key = (fn, ln, tuple(i.caption for i in items))
        if _wt_cache["key"] == key:
            return _wt_cache["val"]
        res = None
        how = ""
        if WT_MENUS:
            k = _wt_key(fn, ln)
            if ln is not None and k in WT_MENUS:
                res = _wt_align(k, items)
                how = "line"
            if res is None:
                # Fallback: find the menu whose captions match what is on screen.
                shown = set(i.caption for i in items)
                best, best_hits = None, 0
                for k in WT_MENUS:
                    hits = sum(1 for c in shown if _wt_find(_wt_caps(k), c) >= 0)
                    if hits == 0:
                        continue
                    if hits > best_hits or (hits == best_hits and ln is not None and abs(_wt_key_line(k) - ln) < abs(_wt_key_line(best) - ln)):
                        best, best_hits = k, hits
                if best is not None and best_hits >= max(1, (len(shown) + 1) // 2):
                    res = _wt_align(best, items)
                    how = "caption"
        WT_STATUS["last"] = "%s:%s %s" % (fn, ln, how or "no match")
        _wt_cache["key"] = key
        _wt_cache["val"] = res
        return res

    def _wt_effect_parts(eff, maybe=False):
        parts = []
        for var, val in eff:
            sign = "+" if val > 0 else "−"
            if var.endswith("_rel"):
                col = WT_GOOD if val > 0 else WT_BAD
            else:
                col = WT_STAT_COLORS.get(var, "#dddddd")
            parts.append("{color=%s}%s %s%d{/color}" % (col, _wt_name(var), sign, abs(val)))
        return parts

    def _wt_days(days):
        days = [d for d in (days or []) if d]
        if not days:
            return ""
        if len(days) == 1:
            return "Day %d" % days[0]
        return "Days %d-%d" % (days[0], days[-1])

    def wt_line(d):
        """Compact hint (1-2 lines) shown under a choice (never raises)."""
        try:
            return _wt_line(d)
        except Exception as e:
            _wt_log("hint failed: %r" % (e,))
            return ""

    def _wt_line(d):
        if not d:
            return ""
        parts = _wt_effect_parts(d.get("eff", []))
        if d.get("ceff"):
            parts.append("{color=%s}{i}maybe: %s{/i}{/color}" % (WT_DIM, ", ".join(_wt_effect_parts(d["ceff"]))))
        if d.get("power"):
            parts.append("{color=#66ccff}⚡ uses power{/color}")
        if not parts:
            parts.append("{color=%s}no stat change{/color}" % WT_DIM)
        line = "   ".join(parts)
        cons = d.get("cons") or []
        if cons:
            big = [c for c in cons if (c.get("note") or "").startswith("BIG BRANCH")]
            locks = [c for c in cons if c["mode"] == "lock"]
            opens = [c for c in cons if c["mode"] != "lock"]
            tags = []
            if big:
                tags.append("{color=%s}⚠ BIG BRANCH{/color}" % WT_FLAG)
            if opens:
                days = sorted({x for c in opens for x in c.get("days", [])})
                tags.append("{color=%s}★ changes later story (%s){/color}" % (WT_GOOD, _wt_days(days)))
            if locks:
                days = sorted({x for c in locks for x in c.get("days", [])})
                tags.append("{color=%s}✗ closes off %d thing%s (%s){/color}" % (WT_BAD, len(locks), "" if len(locks) == 1 else "s", _wt_days(days)))
            line += "\n" + "   ".join(tags)
        return line

    _WT_OPS = {">=": "≥", "<=": "≤", "==": "=", "!=": "≠"}

    def _wt_val(var):
        try:
            v = getattr(store, var)
        except Exception:
            return None
        return v

    def _wt_fmt_val(v):
        if v is True: return "yes"
        if v is False: return "no"
        if v is None: return "—"
        return str(v)

    def wt_requirement(cond):
        """Readable version of a choice condition, with current values (never raises)."""
        try:
            return _wt_requirement(cond)
        except Exception as e:
            _wt_log("requirement failed: %r" % (e,))
            return _wt_esc(cond or "")

    def _wt_requirement(cond):
        if not cond:
            return ""
        text = cond
        text = _wt_re.sub(r"['\"](\w+)['\"]\s+not\s+in\s+labels_visites_partie", lambda m: "scene not done yet", text)
        text = _wt_re.sub(r"['\"](\w+)['\"]\s+in\s+labels_visites_partie", lambda m: "scene already done", text)
        for op, rep in _WT_OPS.items():
            text = text.replace(op, rep)
        text = _wt_re.sub(r'"([^"]*)"', r"\1", text)
        text = _wt_re.sub(r"\bnot\s+(\w+)", lambda m: "NOT " + _wt_name(m.group(1)), text)
        text = _wt_re.sub(r"\band\b", "AND", text)
        text = _wt_re.sub(r"\bor\b", "OR", text)
        seen = []
        def rep(m):
            w = m.group(0)
            if w in ("AND", "OR", "NOT", "True", "False", "None") or w.isdigit():
                return w
            if hasattr(store, w):
                if w not in seen:
                    seen.append(w)
                return _wt_name(w)
            return w
        text = _wt_re.sub(r"\b[a-z_][a-z0-9_]*\b", rep, text)
        cur = ", ".join("%s %s" % (_wt_name(v), _wt_fmt_val(_wt_val(v))) for v in seen)
        return _wt_esc(text) + ("   {color=%s}(you: %s){/color}" % (WT_DIM, _wt_esc(cur)) if cur else "")

    def _wt_threshold_text(var, ths):
        cur = _wt_val(var)
        bits = []
        for t in ths:
            if t["op"] == "vs":
                bits.append("vs %s (Day %s)" % (_wt_name(t["v"]), t["day"]))
            else:
                bits.append("%s%s (Day %s%s)" % (_WT_OPS.get(t["op"], t["op"]), t["v"], t["day"],
                                                ", route" if t["kind"] == "route" else ""))
        return "%s checked later: %s   {color=%s}(now %s){/color}" % (
            _wt_name(var), ", ".join(bits), WT_DIM, _wt_fmt_val(cur))

    WT_MAX_CONS = 8

    def wt_detail(d, cap):
        """Full detail text for the side panel (never raises)."""
        try:
            return _wt_detail(d, cap)
        except Exception as e:
            _wt_log("details failed: %r" % (e,))
            return ""

    def _wt_detail(d, cap):
        if not d:
            return "{color=%s}No walkthrough data for this choice.{/color}" % WT_DIM
        out = ["{b}%s{/b}" % _wt_esc(_wt_sub(cap))]
        if d.get("cond"):
            out.append("{color=%s}Requires:{/color} %s" % (WT_FLAG, wt_requirement(d["cond"])))
        eff = _wt_effect_parts(d.get("eff", []))
        out.append("{color=%s}Now:{/color} %s" % (WT_FLAG, "   ".join(eff) if eff else "no stat change"))
        if d.get("ceff"):
            out.append("{color=%s}Maybe (depends on stats):{/color} %s" % (WT_DIM, "   ".join(_wt_effect_parts(d["ceff"]))))
        if d.get("power"):
            out.append("{color=#66ccff}⚡ Uses your mind-control power. Power-locked options stay grey until it recharges.{/color}")
        if d.get("scene"):
            out.append("{color=%s}Leads to:{/color} %s" % (WT_FLAG, _wt_esc(d["scene"])))
        cons = d.get("cons") or []
        if cons:
            out.append("")
            out.append("{color=%s}{b}Later consequences{/b}{/color}" % WT_FLAG)
            ranked = sorted(cons, key=lambda c: (not c.get("note"), c["mode"] == "lock"))
            hidden = len(ranked) - WT_MAX_CONS
            for c in ranked[:WT_MAX_CONS]:
                if c["mode"] == "lock":
                    head = "{color=%s}✗ Closes off:{/color}" % WT_BAD
                elif c["mode"] == "set":
                    head = "{color=%s}★ Sets:{/color}" % WT_GOOD
                else:
                    head = "{color=%s}★ Opens a path where:{/color}" % WT_GOOD
                desc = c.get("note") or c.get("txt")
                meta = "%s, %d scene%s" % (_wt_days(c.get("days")), c.get("scenes", 0), "" if c.get("scenes") == 1 else "s")
                if c.get("route"):
                    meta += ", changes which scenes play"
                line = "%s %s  {color=%s}(%s){/color}" % (head, _wt_esc(desc), WT_DIM, meta)
                if c.get("choices"):
                    line += "\n      {color=%s}affects options: %s{/color}" % (WT_DIM, _wt_esc(", ".join(_wt_sub(x) for x in c["choices"][:3])))
                out.append(line)
            if hidden > 0:
                out.append("{color=%s}... and %d more{/color}" % (WT_DIM, hidden))
        rels = d.get("rels") or {}
        if rels:
            out.append("")
            for var, ths in rels.items():
                out.append("{size=-2}" + _wt_threshold_text(var, ths) + "{/size}")
        return "\n".join(out)

    def wt_toggle(field):
        setattr(persistent, field, not getattr(persistent, field))

################################################################################
## Replacement choice screen
################################################################################

style wt_item_vbox is vbox:
    xalign 0.5
    spacing 0

style wt_hint is default:
    font "DejaVuSans.ttf"
    size 20
    xalign 0.5
    text_align 0.5
    outlines [(2, "#000000cc", 0, 0)]
    color "#e8e8e8"

style wt_req is wt_hint:
    color "#ff9a9a"

style wt_panel_text is default:
    font "DejaVuSans.ttf"
    size 21
    outlines [(1, "#000000aa", 0, 0)]
    color "#f0f0f0"

style wt_toggle_button is default
style wt_toggle_button_text is default:
    font "DejaVuSans.ttf"
    size 18
    idle_color "#bbbbbb"
    hover_color "#ffffff"
    outlines [(2, "#000000cc", 0, 0)]

screen choice(items):
    style_prefix "choice"
    default wt_hover = None

    $ wt_on = persistent.wt_enabled
    $ wt_data = wt_menu_data(items) if wt_on else None

    vbox:
        yanchor 0.5
        ypos (0.47 if wt_on else 405)
        spacing (4 if wt_on else gui.choice_spacing)
        for idx, i in enumerate(items):
            $ d = wt_data[idx] if (wt_data and idx < len(wt_data)) else None
            vbox:
                style "wt_item_vbox"
                textbutton i.caption:
                    action i.action
                    hovered SetScreenVariable("wt_hover", idx)
                    unhovered SetScreenVariable("wt_hover", None)
                if wt_on and d:
                    if i.action is None and d.get("cond"):
                        text ("LOCKED - needs: " + wt_requirement(d["cond"])) style "wt_req"
                    text wt_line(d) style "wt_hint"

    if wt_on and persistent.wt_details and wt_data and wt_hover is not None and wt_hover < len(wt_data) and wt_hover < len(items) and wt_data[wt_hover]:
        frame:
            style "default"
            xalign 0.995
            yalign 0.5
            xmaximum 560
            padding (18, 14)
            background Frame(Solid("#0b0b12e6"), 0, 0)
            text wt_detail(wt_data[wt_hover], items[wt_hover].caption) style "wt_panel_text"

    vbox:
        style "default"
        xpos 30
        yalign 0.97
        spacing 2
        if wt_on and not wt_data:
            text ("Walkthrough: no data for this menu (data for %s; %s, %s)" % (WT_STATUS["version"] or WT_DATA_FOR, WT_STATUS["last"], WT_STATUS["load"])) style "wt_toggle_button_text" size 15
        hbox:
            spacing 18
            textbutton ("Walkthrough: " + ("ON" if persistent.wt_enabled else "OFF")):
                style "wt_toggle_button"
                action Function(wt_toggle, "wt_enabled")
            if persistent.wt_enabled:
                textbutton ("Details panel: " + ("ON" if persistent.wt_details else "OFF")):
                    style "wt_toggle_button"
                    action Function(wt_toggle, "wt_details")
