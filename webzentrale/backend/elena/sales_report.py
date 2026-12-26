"""Copyright (c) 2026 Jörg Harzmann. Escaped DE/EN customer output from frozen evidence only."""
import csv
import io
import threading
from datetime import datetime
from xml.sax.saxutils import escape
from fastapi import HTTPException
from .sales_analysis import BERLIN, REASONS, SIMULATION_NOTICE
from .sales_words import tr, STATES

RENDER = threading.BoundedSemaphore(1)


def is_simulation(asset):
    return bool(asset.get("simulation") or (asset.get("source") or {}).get("kind") == "pico"
                or any(asset.get(key, {}).get("state") == "simulation" for key in ("current", "reference")))


def number(value, language):
    if value is None: return "–"
    value = f"{value:,.1f}" if isinstance(value, float) and not value.is_integer() else f"{int(value):,}"
    return value.replace(",", "X").replace(".", ",").replace("X", ".") if language == "de" else value


def date_label(value, language, with_time=False):
    value = datetime.fromisoformat(value).astimezone(BERLIN)
    return value.strftime(("%d.%m.%Y" if language == "de" else "%d/%m/%Y")+(" %H:%M %z" if with_time else ""))


def gaps(period):
    return ", ".join(datetime.fromisoformat(hour["start"]).astimezone(BERLIN).strftime("%H:%M %z")
                     for hour in period.get("hourly_quality", []) if hour["state"] != "usable")


def pair_hour_label(hour, language):
    return date_label(hour["start"], language, True)+" - "+date_label(hour["end"], language, True)


def hour_reason_text(hours, language, minimum):
    if not hours: return tr(REASONS["not_paired"], language)
    result = []
    for hour in hours:
        for code in hour["reasons"]:
            value = tr(REASONS[code], language)
            if code == "counter":
                value += f" ({number(hour['counter_coverage_pct'],language)} %; {tr('Erforderlich mindestens',language)} {number(minimum,language)} %)"
            if hour["quality"].get(code): value += f" ({hour['quality'][code]} {tr('Messpunkte',language)})"
            if code == "counter_rejected": value += f" ({hour['counter_invalid']})"
            result.append(value)
    return "; ".join(result)


def render_csv(snapshot, language, meta):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, delimiter=";")
    def safe(value):
        if isinstance(value, (int, float)): return value
        value = str(value) if value is not None else ""
        return "'" + value if value.lstrip(" \t\r\n\ufeff")[:1] in ("=", "+", "-", "@") or value[:1] in ("\t", "\r") else value
    def row(values): writer.writerow([safe(value) for value in values])
    row([tr("Berichtskennung", language), meta["id"], tr("Regelversion", language), snapshot["rule_version"]])
    row([tr("Aktueller Zeitraum", language), snapshot["window"]["start"], snapshot["window"]["end"]])
    row([tr("Referenzzeitraum", language), snapshot["window"]["reference_start"], snapshot["window"]["reference_end"]])
    row([tr(label, language) for label in ["Anlage", "Datenvertrauen", "Beobachtete Fahrten", "Abdeckung", "Bestätigte Zählerzeit",
        "Vergleichbare Fahrten aktuell", "Vergleichbare Fahrten Referenz", "Prozentänderung", "Lastmittel (messpunktgewichtet)", "Lastmaximum", "Bestätigte Störungsbeginne", "Hinweise und nächste Schritte", "Datenhinweis", "Vergleichsstatus", "Vergleichbare Stunden", "Abdeckung Referenz", "Lücken oder eingeschränkte Stunden aktuell", "Lücken oder eingeschränkte Stunden Referenz"]])
    for asset in snapshot["assets"]:
        a, c = asset["current"], asset["comparison"]
        reasons = "; ".join(tr(REASONS[reason], language) for reason in a["reasons"] if reason != "simulation")
        notes = "; ".join(tr(item["title"], language) + ": " + tr(item["next_step"], language) for item in asset["recommendations"])
        row([asset["name"], tr(STATES[a["state"]], language) + (": " + reasons if reasons else ""),
            a["trips"], a["coverage_pct"], a["counter_coverage_pct"], c["current_trips"], c["reference_trips"],
            c["delta_pct"], a["average_load_pct"], a["max_load_pct"], a["fault_episodes"], notes,
            tr(SIMULATION_NOTICE, language) if is_simulation(asset) else "",
            tr("Teilvergleich" if c.get("partial") else "Vergleich verfügbar" if c["available"] else "Vergleich nicht freigegeben",language),
            c["matched_hours"], asset["reference"]["coverage_pct"], gaps(a), gaps(asset["reference"])])
    for limitation in snapshot["limitations"]: row([tr(limitation, language)])
    detailed = [asset for asset in snapshot["assets"] if asset["comparison"].get("hour_pairs") is not None]
    if detailed:
        row([]); row([tr("Stundenpaare und Ausschlussgründe",language)])
        row([tr(label,language) for label in ("Anlage","Aktueller Zeitraum","Referenzzeitraum","Vergleichsstatus","Ausschlussgrund aktuell","Ausschlussgrund Referenz","Übergreifender Ausschlussgrund","Fahrten aktuell","Fahrten Referenz","Datenhinweis")])
        for asset in detailed:
            comparison = asset["comparison"]
            for pair in comparison["hour_pairs"]:
                row([asset["name"], "; ".join(pair_hour_label(h,language) for h in pair["current"]),
                     "; ".join(pair_hour_label(h,language) for h in pair["reference"]),
                     tr("Verglichen" if pair["included"] else "Ausgeschlossen",language),
                     hour_reason_text(pair["current"],language,comparison["hour_required_counter_pct"]),
                     hour_reason_text(pair["reference"],language,comparison["hour_required_counter_pct"]),
                     "; ".join(tr(REASONS[code],language) for code in pair["reasons"]),
                     "; ".join(number(h["trips"],language) for h in pair["current"]),
                     "; ".join(number(h["trips"],language) for h in pair["reference"]),
                     tr(SIMULATION_NOTICE,language) if is_simulation(asset) else ""])
    return ("\ufeff" + stream.getvalue()).encode("utf-8")


def render_pdf(snapshot, language, meta):
    if not RENDER.acquire(timeout=5): raise HTTPException(429, "Kundenbericht wird vorbereitet; bitte erneut versuchen")
    try:
        return _pdf(snapshot, language, meta)
    finally:
        RENDER.release()


def _pdf(snapshot, language, meta):
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.graphics.shapes import Drawing, Rect, String, Line
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from pathlib import Path
    import reportlab

    # Font registration is idempotent and uses the installed report package, never a network resource.
    font = "ElenaReport"
    font_directory = Path(reportlab.__file__).parent / "fonts"
    font_notice = (font_directory / "bitstream-vera-license.txt").read_text(encoding="utf-8").split("Copyright FAQ")[0].strip()
    if font not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont(font, str(font_directory / "Vera.ttf")))
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle("Elena", fontName=font, fontSize=9, leading=13, spaceAfter=6, wordWrap="CJK"))
    styles.add(ParagraphStyle("ElenaTitle", parent=styles["Elena"], fontSize=20, leading=26, textColor=colors.HexColor("#123342")))
    styles.add(ParagraphStyle("ElenaHeading", parent=styles["Elena"], fontSize=12, leading=17, spaceBefore=9))
    p = lambda text, style="Elena": Paragraph(escape(str(text)), styles[style])
    t = lambda text: tr(text, language)
    n = lambda value: number(value, language)
    win = snapshot["window"]
    output = io.BytesIO()
    story = [p("ELENA · " + t("Kundenbericht"), "ElenaTitle"), p(snapshot["assets"][0]["customer_name"], "ElenaHeading")]
    simulated = [asset["name"] for asset in snapshot["assets"] if is_simulation(asset)]
    if simulated:
        story += [p(t(SIMULATION_NOTICE)), p(t("Simulationsanlagen")+": "+", ".join(simulated))]
    for label, start, end in [("Aktueller Zeitraum", "start", "end"), ("Referenzzeitraum", "reference_start", "reference_end")]:
        story.append(p(f"{t(label)}: {date_label(win[start], language, win.get('unit') in ('hour','day'))} – {date_label(win[end], language, win.get('unit') in ('hour','day'))} ({t('Ende exklusiv')}, Europe/Berlin)"))
    alignment = {"hour": "Vorherige Stunde", "day": "Gleiche Uhrzeiten am Vortag", "year":"Vorherige 365 Tage; Wochentage und Feiertage nicht bereinigt"}.get(win.get("unit"), "Gleiche Wochentage")
    story += [p(t(alignment)), p(t("Beobachtete Werte ohne Hochrechnung. Vergleich nur auf beidseitig ausreichend belegten Stunden.")),
              p(t("Nur aktuell freigegebene Anlagen enthalten.")), p(f"{t('Berichtskennung')}: {meta['id']} · {t('Regelversion')}: {snapshot['rule_version']}"),
              p(f"{t('Gespeicherter Berichtstand')} · {t('Erstellt')}: {date_label(meta['created_at'], language)}"), Spacer(1, 10)]
    summary = [[p(t(label)) for label in ["Anlage", "Datenvertrauen", "Fahrten", "Abdeckung"]]]
    for asset in snapshot["assets"]:
        value = asset["current"]
        summary.append([p(asset["name"]), p(t(STATES[value["state"]])), p(n(value["trips"])), p(n(value["coverage_pct"])+" %")])
    overview = Table(summary, colWidths=[225, 125, 70, 80], repeatRows=1, hAlign="LEFT")
    overview.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#e8f4f1")),("VALIGN",(0,0),(-1,-1),"TOP")]))
    story += [p(t("Anlagenübersicht"), "ElenaHeading"), overview, Spacer(1, 12), *[p(t(value)) for value in snapshot["limitations"]]]
    for index, asset in enumerate(snapshot["assets"]):
        story.append(PageBreak())
        a, b, c = asset["current"], asset["reference"], asset["comparison"]
        story += [p(asset["name"], "ElenaHeading"), p(asset["address"]),
                  p(f"{t('Auswertungsquelle')}: {asset['source']['name'] if asset['source'] else '–'}"),
                  p(f"{t('Baujahr')}: {asset['commissioned_year'] or '–'} · {t('Nennlast')}: {asset['rated_load_kg'] or '–'} kg")]
        if is_simulation(asset): story.append(p(t(SIMULATION_NOTICE)))
        rows = [[p(t("Datenbasis")), p(t("Aktueller Zeitraum")), p(t("Referenz"))]]
        for label, key, suffix in [("Datenvertrauen", "state", ""), ("Beobachtete Fahrten", "trips", ""),
            ("Abdeckung", "coverage_pct", " %"), ("Bestätigte Zählerzeit", "counter_coverage_pct", " %"),
            ("Lastmittel (messpunktgewichtet)", "average_load_pct", " %"), ("Lastmaximum", "max_load_pct", " %"),
            ("Bestätigte Störungsbeginne", "fault_episodes", ""), ("Störungsmessungen", "fault_samples", "")]:
            values = [t(STATES[x[key]]) if key == "state" else n(x[key])+suffix for x in (a, b)]
            rows.append([p(t(label)), *[p(value) for value in values]])
        table = Table(rows, colWidths=[230, 135, 135], repeatRows=1, hAlign="LEFT")
        table.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#e8f4f1")), ("VALIGN", (0,0), (-1,-1), "TOP"), ("BOTTOMPADDING", (0,0), (-1,-1), 5)]))
        story += [table, p(t("Datenvertrauen ist keine zugesicherte Anlagenverfügbarkeit."))]
        for label,period in [('Aktueller Zeitraum',a),('Referenz',b)]:
            if 'long_term' in period:
                proof=period['long_term']
                story.append(p(f"{t(label)} · {t('Geprüfte Archivstunden')}: {proof['verified_hours']}/{proof['available_hours']} · {t('Lastmittel (zeitgewichtet, geprüfte Archivstunden)')}: {n(proof['weighted_load_pct'])} %"))
        if c["available"]:
            if c.get("partial"): story.append(p(t(REASONS["partial"])))
            text = f"{t('Vergleichbare Stunden')}: {c['matched_hours']} ({n(c['matched_pct'])} %). {t('Fahrten')}: {n(c['reference_trips'])} -> {n(c['current_trips'])}. {t('Änderung')}: {n(c['delta_trips'])}"
            if c["delta_pct"] is not None: text += f" ({n(c['delta_pct'])} %)"
            if c["from_zero"]: text += ". " + t("Vorher null bestätigte Fahrten; keine Prozentänderung")
            story.append(p(text))
        else: story.append(p(t("Vergleich nicht freigegeben")))
        for reason in dict.fromkeys(a["reasons"]+a["warnings"]+b["reasons"]+b["warnings"]+c["reasons"]):
            if reason not in ("simulation", "partial"): story.append(p(t(REASONS[reason])))
        for label, value in [("Lücken oder eingeschränkte Stunden aktuell", a), ("Lücken oder eingeschränkte Stunden Referenz", b)]:
            if value.get("hourly_quality") is not None:
                story.append(p(t(label)+": "+(gaps(value) or t("Keine"))))
        story.append(p(t("Stundenprofil · Europe/Berlin"), "ElenaHeading"))
        hours = [0]*24
        for at, count in a["by_hour"].items(): hours[datetime.fromisoformat(at).astimezone(BERLIN).hour] += count
        chart = Drawing(500, 100)
        chart.add(Line(0, 20, 495, 20, strokeColor=colors.HexColor("#d0dadd")))
        for hour, count in enumerate(hours):
            chart.add(Rect(hour*20.5, 20, 13, max(1, count/max(1,max(hours))*65), fillColor=colors.HexColor("#409b8a"), strokeColor=None))
            if hour%4 == 0: chart.add(String(hour*20.5, 5, f"{hour:02d}", fontName=font, fontSize=8))
        story.append(chart)
        floors = sorted(a["floor_arrivals"].items(), key=lambda item:item[1], reverse=True)
        story.append(p(t("Zuordenbare Haltestellenankünfte")+": "+(", ".join(f"{floor}: {n(count)}" for floor,count in floors) or "–")))
        story.append(p(t("Hinweise und nächste Schritte"), "ElenaHeading"))
        for rec in asset["recommendations"]:
            story += [p(t(rec["title"])), p(t(rec["next_step"]))]
        if not asset["recommendations"]: story.append(p(t("Keine automatische Empfehlung abgeleitet")))
        if win.get("unit") == "day" and c.get("hour_pairs") is not None:
            story += [PageBreak(),p(asset["name"]+" · "+t("Stundenpaare und Ausschlussgründe"),"ElenaHeading")]
            if is_simulation(asset): story.append(p(t(SIMULATION_NOTICE)))
            pairs=c["hour_pairs"]
            used=sum(pair["included"] for pair in pairs)
            story.append(p(f"{t('Verglichen')}: {used} · {t('Ausgeschlossen')}: {len(pairs)-used}"))
            def side(hours):
                return "\n".join(pair_hour_label(hour,language)+f" · {t('Fahrten')}: {n(hour['trips'])} · {t('Abdeckung')}: {n(hour['coverage_pct'])} % · {t('Bestätigte Zählerzeit')}: {n(hour['counter_coverage_pct'])} %" for hour in hours)
            rows=[[p(t(label)) for label in ("Aktueller Zeitraum","Referenzzeitraum","Vergleichsstatus")]]
            for pair in sorted(pairs,key=lambda value:not value["included"]):
                rows.append([p(side(pair["current"])+"\n"+hour_reason_text(pair["current"],language,c["hour_required_counter_pct"])),
                             p(side(pair["reference"])+"\n"+hour_reason_text(pair["reference"],language,c["hour_required_counter_pct"])),
                             p(t("Verglichen" if pair["included"] else "Ausgeschlossen")+"\n"+"; ".join(t(REASONS[code]) for code in pair["reasons"]))])
            detail=Table(rows,colWidths=[195,195,110],repeatRows=1,hAlign="LEFT")
            detail.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#e8f4f1")),("VALIGN",(0,0),(-1,-1),"TOP"),("BOTTOMPADDING",(0,0),(-1,-1),7),("LINEBELOW",(0,0),(-1,-1),.3,colors.HexColor("#d0dadd"))]))
            story.append(detail)
    def footer(canvas, document):
        canvas.saveState()
        canvas.setFont(font, 8)
        canvas.drawString(40, 23, "ELENA · " + t("Kundenbericht"))
        canvas.drawRightString(A4[0]-40, 23, t("Seite")+" "+str(document.page))
        canvas.restoreState()
    SimpleDocTemplate(output, pagesize=A4, rightMargin=42, leftMargin=42, topMargin=36, bottomMargin=40, title="ELENA " + t("Kundenbericht"), author="ELENA", subject=font_notice, invariant=1).build(story, onFirstPage=footer, onLaterPages=footer)
    return output.getvalue()
