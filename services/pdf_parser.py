import pdfplumber
import re
from datetime import datetime


class PDFParser:

    @staticmethod
    def parse(filepath: str) -> dict:
        try:
            with pdfplumber.open(filepath) as pdf:
                text = "\n".join(page.extract_text() or "" for page in pdf.pages)
            if "TRADE REPUBLIC" in text.upper():
                return PDFParser._parse_trade_republic(text)
            elif "Sparkasse" in text or "SPARKASSE" in text:
                return PDFParser._parse_sparkasse(text)
            else:
                return {"error": "Unbekanntes PDF-Format. Nur Sparkasse und Trade Republic werden unterstützt."}
        except Exception as e:
            return {"error": str(e)}

    @staticmethod
    def _parse_trade_republic(text: str) -> dict:
        result = {
            "type": "trade_republic",
            "cash_balance": None,
            "total_interest": 0.0,
            "stocks": {},
            "transactions": [],
        }

        # Cash-Endsaldo
        cash_match = re.search(
            r'Cashkonto\s+([\d.,]+)\s*€\s+([\d.,]+)\s*€\s+([\d.,]+)\s*€\s+([\d.,]+)\s*€', text
        )
        if cash_match:
            result["cash_balance"] = PDFParser._parse_amount(cash_match.group(4))
        if result["cash_balance"] is None:
            natixis = re.search(r'Natixis\s+([\d.,]+)\s*€', text)
            if natixis:
                result["cash_balance"] = PDFParser._parse_amount(natixis.group(1))

        MONTH_MAP = {
            'Jan': 1, 'Jan.': 1, 'Feb': 2, 'Feb.': 2,
            'März': 3, 'Mär': 3, 'Mär.': 3,
            'Apr': 4, 'Apr.': 4, 'Mai': 5,
            'Juni': 6, 'Jun': 6, 'Jun.': 6,
            'Juli': 7, 'Jul': 7, 'Jul.': 7,
            'Aug': 8, 'Aug.': 8,
            'Sept': 9, 'Sept.': 9, 'Sep': 9, 'Sep.': 9,
            'Okt': 10, 'Okt.': 10, 'Nov': 11, 'Nov.': 11,
            'Dez': 12, 'Dez.': 12,
        }
        MONTHS_PAT = '|'.join(re.escape(k) for k in sorted(MONTH_MAP.keys(), key=len, reverse=True))

        def make_date(day, month_str, year):
            m = MONTH_MAP.get(str(month_str).rstrip('.'), 0)
            if not m:
                return None
            try:
                return datetime(int(year), m, int(day)).strftime('%Y-%m-%d')
            except Exception:
                return None

        SKIP_RE = re.compile(
            r'^(?:Trade Republic Bank|Brunnenstraße 19|10119 Berlin|www\.trade|'
            r'AG Charlottenburg|Umsatzsteuer-ID|Geschäftsführer|Andreas Torner|'
            r'Gernot|Christian Hecker|Thomas Pischke|Erstellt am|'
            r'TRADE REPUBLIC BANK GMBH|DATUM\s+TYP|KONTOÜBERSICHT|UMSATZÜBERSICHT|'
            r'BARMITTELÜBERSICHT|TREUHANDKONTEN|GELDMARKTFONDS|BNP Paribas|'
            r'PRODUKT\s+ANFANG|HINWEISE|Bitte überprüfe|Nennbetrag|'
            r'angegebene Kontostand|Kontoauszug gilt|genehmigt,|'
            r'über unseren Kunden|geschützt\.|Die Anteile|Die Guthaben|'
            r'Cashkonto|Natixis|LU30)'
        )

        lines = [l.strip() for l in text.split('\n') if l.strip()]
        clean = [l for l in lines if not SKIP_RE.match(l)]
        n = len(clean)

        # Typ-Zeile: "Handel 494,33 € 505,67 €" oder "Sept. Handel 500,00 € ..."
        TYP_RE = re.compile(
            rf'^(?:(?:{MONTHS_PAT})\s+)?'
            r'(Überweisung|Handel|Zinsen|Ertrag)'
            r'(.*?)'
            r'\s+([\d.,]+)\s*€'
            r'(?:\s+[\d.,]+\s*€)?$'
        )
        YEAR_RE = re.compile(r'^(20\d{2})\s*(.*)')
        DAY_RE = re.compile(rf'^(\d{{1,2}})\s*(?:({MONTHS_PAT})\s*)?(.*)')

        pending_day = None
        pending_month = None
        pending_desc_prefix = ''

        i = 0
        while i < n:
            line = clean[i]

            # Typ-Zeile?
            tm = TYP_RE.match(line)
            if tm:
                # Monat aus Zeilenanfang (z.B. "Sept. Handel ...")
                month_prefix_m = re.match(rf'^({MONTHS_PAT})\s+', line)
                month_from_prefix = month_prefix_m.group(1).rstrip('.') if month_prefix_m else None

                typ = tm.group(1)
                desc_mid = (tm.group(2) or '').strip()
                amount = PDFParser._parse_amount(tm.group(3))  # ERSTER Betrag

                month = pending_month or month_from_prefix

                # Jahr + Beschreibungsreste sammeln
                year = None
                extras = []
                j = i + 1
                while j < n:
                    nxt = clean[j]
                    ym = YEAR_RE.match(nxt)
                    if ym:
                        year = ym.group(1)
                        rest = ym.group(2).strip()
                        if rest:
                            extras.append(rest)
                        j += 1
                        # Nach Jahr: noch eine Zeile die nur Desc-Rest enthält?
                        # (kein neues Datum, kein Typ, kein Jahr)
                        while j < n:
                            nxt2 = clean[j]
                            if (re.match(r'^\d{1,2}\s', nxt2)    # neues Datum
                                    or re.match(r'^20\d{2}', nxt2)  # Jahr
                                    or TYP_RE.match(nxt2)):          # neuer Typ
                                break
                            # Nur anhängen wenn es kein Header-Skip ist
                            extras.append(nxt2)
                            j += 1
                            # Maximal 1 Zusatzzeile nach dem Jahr
                            break
                        break
                    else:
                        break

                i = j  # Weiter nach dem konsumierten Block

                if not year:
                    year = '2025'

                desc = ' '.join(filter(None, [pending_desc_prefix, desc_mid] + extras))
                desc = re.sub(r'\s+', ' ', desc).strip()

                date_str = None
                if pending_day and month:
                    date_str = make_date(pending_day, month, year)

                if date_str:
                    tx_type, category, title = PDFParser._classify_tr(typ, desc)
                    result["transactions"].append({
                        "date": date_str,
                        "title": title,
                        "amount": amount,
                        "type": tx_type,
                        "category": category,
                        "note": f"Trade Republic | {typ}",
                    })
                    if typ == 'Zinsen':
                        result["total_interest"] += amount
                    if typ == 'Handel':
                        PDFParser._extract_stock(desc, amount, result["stocks"])

                pending_day = None
                pending_month = None
                pending_desc_prefix = ''
                continue

            # Nur Jahr → überspringen
            if re.match(r'^20\d{2}\s*$', line):
                i += 1
                continue

            # Tag-Zeile?
            dm = DAY_RE.match(line)
            if dm:
                pending_day = dm.group(1)
                pending_month = (dm.group(2) or '').rstrip('.') or None
                pending_desc_prefix = (dm.group(3) or '').strip()
                i += 1
                continue

            i += 1

        # Aktien aufbereiten
        for isin, stock in result["stocks"].items():
            qty = stock["total_quantity"]
            cost = stock["total_cost"]
            stock["avg_buy_price"] = round(cost / qty, 4) if qty > 0 else 0.0
            stock["total_quantity"] = round(qty, 6)

        result["stocks"] = {
            isin: s for isin, s in result["stocks"].items()
            if s["total_quantity"] > 0.0001
        }
        return result

    @staticmethod
    def _classify_tr(typ, desc):
        d = desc.lower()
        if typ == 'Überweisung':
            return 'income', 'Other Income', f"TR: {desc[:80]}"
        elif typ == 'Zinsen':
            return 'income', 'Investment', "TR: Zinsen"
        elif typ == 'Ertrag':
            return 'expense', 'Investment', "TR: Vorabpauschale"
        elif typ == 'Handel':
            if 'buy trade' in d or 'savings plan' in d:
                return 'expense', 'Investment', f"TR: {desc[:80]}"
            else:
                return 'income', 'Investment', f"TR: {desc[:80]}"
        return 'expense', 'Other Expense', f"TR: {desc[:80]}"

    @staticmethod
    def _extract_stock(desc, amount, stocks):
        m = re.search(
            r'(Buy trade|Sell trade|Savings plan execution)\s+'
            r'([A-Z]{2}[A-Z0-9]{10})\s+'
            r'(.+?),?\s*quantity:\s*([\d.]+)',
            desc, re.IGNORECASE
        )
        if not m:
            return
        trade_type = m.group(1)
        isin = m.group(2)
        name = re.sub(r'\s*[\d.,]+\s*€.*', '', m.group(3)).strip().rstrip(',')
        name = re.sub(r'\s+', ' ', name)
        quantity = float(m.group(4))

        if isin not in stocks:
            stocks[isin] = {"isin": isin, "name": name,
                            "ticker": PDFParser._isin_to_ticker(isin),
                            "total_quantity": 0.0, "total_cost": 0.0}
        else:
            if len(name) > len(stocks[isin]["name"]):
                stocks[isin]["name"] = name

        if "Sell" in trade_type:
            stocks[isin]["total_quantity"] -= quantity
        else:
            stocks[isin]["total_quantity"] += quantity
            stocks[isin]["total_cost"] += amount

    # ── SPARKASSE ─────────────────────────────────────────────────────
    @staticmethod
    def _parse_sparkasse(text):
        result = {"type": "sparkasse", "transactions": [],
                  "opening_balance": None, "closing_balance": None}

        m = re.search(r'Kontostand am \d{2}\.\d{2}\.\d{4},\s*Auszug Nr\.\s*\d+\s+([\d.,]+)', text)
        if m:
            result["opening_balance"] = PDFParser._parse_amount(m.group(1))
        m = re.search(r'Kontostand am \d{2}\.\d{2}\.\d{4} um \d{2}:\d{2} Uhr\s+([\d.,]+)', text)
        if m:
            result["closing_balance"] = PDFParser._parse_amount(m.group(1))

        FOOTER = {'Sparkasse','Erlangen','Hugenottenplatz','HR NR','Anstalt',
            'Sparkassen-Finanzgruppe','Vorstand:','Johannes','Matthias','Verena',
            'Telefon 09131','Fax 09131','info@sparkasse','https://www.sparkasse',
            'SWIFT-Adresse','BLZ:','USt-IdNr','Seite ','direkt GIRO','Kontoauszug 5',
            'Datum Erläuterung','Betrag EUR','Entgeltabschluss:','Grundpreis',
            'Abrechnung','Rechnungsnummer:','Hinweise zum Kontoauszug','Sehr geehrte',
            'bitte prüfen Sie','Einwendungen gegen','Kontostand','Anzahl Anlagen',
            'Guthaben sind','Allgemeinen Geschäfts','Mit freundlichen','Ihre Sparkasse',
            'maschinell erstellt','Rechnungsabschlüsse','Gutschriften aus','Schecks und',
            'Soweit als','Dieser Brief','Dieser Kontoauszug',
            'l Einwendungen','l Der ','l Rechnungs','l Gutschriften',
            'l Schecks','l Soweit','l Dieser'}
        IGNORE = {'BIC /','IBAN:','EDEKDEHHXXX','BYLADEM1ERH','PPLXLUL2',
                  'Gläubiger-ID:','Debitk.11','DE93 ','DE39 ','DE38 ','LU89'}

        date_re = re.compile(
            r'^(\d{2}\.\d{2}\.\d{4})\s*(.+?)\s+([+-]?\d{1,3}(?:\.\d{3})*,\d{2})\s*$'
        )
        raw = []
        cur = None
        for line in text.split('\n'):
            s = line.strip()
            if not s: continue
            if any(f in s for f in FOOTER): continue
            m = date_re.match(s)
            if m:
                if cur: raw.append(cur)
                try:
                    d = datetime.strptime(m.group(1), "%d.%m.%Y").strftime("%Y-%m-%d")
                except ValueError:
                    d = m.group(1)
                title = re.sub(r'\s*/\s*Wert:\s*\d{2}\.\d{2}\.\d{4}', '', m.group(2)).strip()
                cur = {'date': d, 'title': title,
                       'amount': PDFParser._parse_amount(m.group(3)), 'extra': []}
            else:
                if cur and s and not any(x in s for x in IGNORE):
                    cur['extra'].append(s)
        if cur: raw.append(cur)

        for tx in raw:
            amt = tx['amount']
            title = tx['title']
            if tx['extra']:
                useful = [e for e in tx['extra']
                          if len(e) > 8 and not e.startswith('DE') and not e.startswith('LU')]
                if useful:
                    title = title + ' – ' + useful[0]
            title = title[:120]
            tx_type = 'income' if amt >= 0 else 'expense'
            tl = title.lower()
            if any(k in tl for k in ['gehalt','lohn','salary']): cat = 'Salary'
            elif any(k in tl for k in ['miete','rent','steinmetz','nachzahlung']): cat = 'Rent'
            elif any(k in tl for k in ['apple pay','dig.karte']): cat = 'Groceries'
            elif any(k in tl for k in ['paypal','ebay','amazon']): cat = 'Entertainment'
            elif any(k in tl for k in ['entgelt','gebühr','grundpreis']): cat = 'Utilities'
            elif any(k in tl for k in ['landkreis','landratsamt','afbg','bafög']): cat = 'Other Income'
            elif any(k in tl for k in ['trade republic','direct debit']): cat = 'Investment'
            elif 'lastschrift' in tl: cat = 'Other Expense'
            else: cat = 'Other Income' if tx_type == 'income' else 'Other Expense'
            result["transactions"].append({
                "date": tx['date'], "title": title,
                "amount": abs(amt), "type": tx_type,
                "category": cat, "note": "Importiert von Sparkasse"
            })
        return result

    @staticmethod
    def _isin_to_ticker(isin):
        # Bekannte Ticker-Mappings (yfinance-kompatibel)
        # Falls ein Ticker nicht funktioniert: in der App manuell korrigieren
        known = {
            "IE000BI8OT95": None,          # Amundi Core MSCI World - via ISIN-Suche
            "US8740541094": "TTWO",        # Take-Two Interactive
            "US26740W1099": "QBTS",        # D-Wave Quantum
            "LU3041245716": None,            # BNP InstiCash (Geldmarkt)
        }
        return known.get(isin, None)

    @staticmethod
    def _parse_amount(s):
        if not s: return 0.0
        try:
            c = str(s).strip()
            neg = c.startswith('-')
            c = c.lstrip('+-').replace('.','').replace(',','.')
            return -float(c) if neg else float(c)
        except (ValueError, AttributeError):
            return 0.0