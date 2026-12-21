################################################################################
## Twisted Thoughts - Cheat Mod (for game version 0.35)
##
## Feature set follows the MindControl cheat mod by Sether0; rewritten for 0.35 by
## Patchez: https://github.com/Patchezz/twisted-thoughts-patchez
##
## A "Cheats" button (bottom right, in game) or Shift+C opens a stat editor:
## money, modifiers to assign, Perversity, Virility, Stamina, Authority, every
## relationship, and the mind-control power (Normal / Instant recharge).
##
## Install: put this file in the game/ folder. Uninstall: delete it (and its .rpyc).
## Saves made with it load fine without it. It only edits values the game already
## has: anything missing on a newer game version is skipped, never created, and
## problems go to log.txt as "CHEATMOD:" lines.
################################################################################

init offset = 60

default persistent.ptc_show_button = True
default ptc_instant_power = False

init python:
    PTC_STATS = [
        # (variable, label, hint)
        ("richard_argent", "Money", ""),
        ("nb_choix", "Modifiers to assign", ""),
        ("per", "Perversity", "0 = none, 100+ = max"),
        ("hard_love", "Virility", "lower is better: 50 = min, 10 = max"),
        ("max_love", "Stamina", "60 = min, 110+ = max"),
        ("dom", "Authority", "0 = none, 100+ = max"),
    ]
    # (variable, character name tag); the game keeps relationships between 1 and 100
    PTC_RELS = [
        ("rosie_rel", "[Rosie]"), ("mia_rel", "[Mia]"), ("joyce_rel", "[Joyce]"),
        ("emilie_rel", "[Emilie]"), ("elise_rel", "[Elise]"), ("kate_rel", "[Kate]"),
        ("anna_rel", "[Anna]"), ("bao_rel", "[Bao]"), ("leroy_rel", "[Leroy]"),
        ("mindy_rel", "[Mindy]"), ("natalia_rel", "[Natalia]"), ("casal_rel", "[Casal]"),
    ]
    PTC_POWER = "richard_power"
    _ptc_logged = set()

    def _ptc_log(msg):
        if msg in _ptc_logged:
            return
        _ptc_logged.add(msg)
        try:
            renpy.log("CHEATMOD: " + msg)
        except Exception:
            pass

    def ptc_has(var):
        """True when the game has this variable as a number (bools are not stats)."""
        v = getattr(store, var, None)
        return isinstance(v, int) and not isinstance(v, bool)

    def ptc_get(var):
        return getattr(store, var, 0) if ptc_has(var) else 0

    def ptc_name(tag):
        try:
            return renpy.substitute(tag)
        except Exception:
            return tag.strip("[]")

    def ptc_set(var, value, low=0, high=None):
        if not ptc_has(var):
            _ptc_logged.add("skip " + var)
            return
        try:
            value = max(low, int(value))
            if high is not None:
                value = min(high, value)
            setattr(store, var, value)
        except Exception as e:
            _ptc_log("set %s failed: %r" % (var, e))
        renpy.restart_interaction()

    def ptc_add(var, delta, low=0, high=None):
        ptc_set(var, ptc_get(var) + delta, low, high)

    def ptc_ask(var, label, low=0, high=None):
        """Type a new value (opens Ren'Py's input box in its own context)."""
        try:
            raw = renpy.call_in_new_context("ptc_input", label, str(ptc_get(var)))
        except Exception as e:
            _ptc_log("input failed: %r" % (e,))
            return
        raw = (raw or "").strip()
        if raw.lstrip("-").isdigit():
            ptc_set(var, int(raw), low, high)

    def ptc_toggle_power():
        store.ptc_instant_power = not store.ptc_instant_power
        _ptc_recharge()
        renpy.restart_interaction()

    def _ptc_recharge():
        """With instant recharge on, the power is ready again at every interaction."""
        try:
            if getattr(store, "ptc_instant_power", False) and hasattr(store, PTC_POWER):
                if getattr(store, PTC_POWER) is False:
                    setattr(store, PTC_POWER, True)
        except Exception as e:
            _ptc_log("recharge failed: %r" % (e,))

    config.start_interact_callbacks.append(_ptc_recharge)
    if "ptc_button" not in config.overlay_screens:
        config.overlay_screens.append("ptc_button")

label ptc_input(label, current):
    $ _ptc_value = renpy.input("%s (now %s):" % (label, current), length=7, allow="-0123456789")
    return _ptc_value

style ptc_text is default:
    font "DejaVuSans.ttf"
    size 22
    color "#f0f0f0"
    outlines [(1, "#000000aa", 0, 0)]

style ptc_dim is ptc_text:
    size 16
    color "#b9b9b9"

style ptc_button is default:
    padding (8, 2)
    background "#ffffff14"
    hover_background "#ffffff33"

style ptc_button_text is ptc_text:
    size 20
    idle_color "#dddddd"
    hover_color "#ffffff"

screen ptc_button():
    zorder 90
    if not main_menu and not _menu:
        key "C" action ToggleScreen("ptc_menu")
        if persistent.ptc_show_button:
            textbutton "Cheats":
                style "ptc_button"
                text_style "ptc_button_text"
                align (0.995, 0.995)
                action ToggleScreen("ptc_menu")

screen ptc_row(var, label, hint, low=0, high=None, steps=(1, 10)):
    hbox:
        spacing 10
        text label style "ptc_text" min_width 260
        textbutton str(ptc_get(var)):
            style "ptc_button"
            text_style "ptc_button_text"
            xminimum 90
            action Function(ptc_ask, var, label, low, high)
        for s in reversed(steps):
            textbutton ("-%d" % s) style "ptc_button" text_style "ptc_button_text" action Function(ptc_add, var, -s, low, high)
        for s in steps:
            textbutton ("+%d" % s) style "ptc_button" text_style "ptc_button_text" action Function(ptc_add, var, s, low, high)
        if hint:
            text hint style "ptc_dim" yalign 0.5

screen ptc_menu():
    modal True
    zorder 95
    key "game_menu" action Hide("ptc_menu")
    frame:
        align (0.5, 0.5)
        padding (24, 18)
        background Frame(Solid("#0b0b12f0"), 0, 0)
        vbox:
            spacing 6
            hbox:
                xfill True
                text "{b}Cheat Mod{/b}  {size=-6}for Twisted Thoughts 0.35 (after Sether0's MindControl cheat mod){/size}" style "ptc_text"
                textbutton "Close" style "ptc_button" text_style "ptc_button_text" xalign 1.0 action Hide("ptc_menu")
            null height 6
            text "Click a value to type it, or use the buttons." style "ptc_dim"
            for var, label, hint in PTC_STATS:
                if ptc_has(var):
                    use ptc_row(var, label, hint, 0, None, (1, 10))
            null height 8
            text "{b}Relationships{/b} (1-100)" style "ptc_text"
            $ ptc_rels = [r for r in PTC_RELS if ptc_has(r[0])]
            $ ptc_half = (len(ptc_rels) + 1) // 2
            hbox:
                spacing 30
                for ptc_col in (ptc_rels[:ptc_half], ptc_rels[ptc_half:]):
                    vbox:
                        spacing 4
                        for var, tag in ptc_col:
                            use ptc_row(var, ptc_name(tag), "", 1, 100, (5,))
            null height 8
            if hasattr(store, PTC_POWER):
                hbox:
                    spacing 14
                    text "Mind-control power:" style "ptc_text"
                    textbutton ("Instant recharge" if ptc_instant_power else "Normal"):
                        style "ptc_button"
                        text_style "ptc_button_text"
                        action Function(ptc_toggle_power)
                    text ("{color=#7dff8a}ready{/color}" if getattr(store, PTC_POWER, False) else "{color=#ff9900}used{/color}") style "ptc_text"
            null height 6
            hbox:
                spacing 14
                textbutton ("Cheats button: " + ("shown" if persistent.ptc_show_button else "hidden (Shift+C opens this)")):
                    style "ptc_button"
                    text_style "ptc_button_text"
                    action ToggleField(persistent, "ptc_show_button")
