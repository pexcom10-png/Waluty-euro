import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="Trendy walutowe NBP", layout="centered")
st.title("Trendy na rynku walutowym (NBP)")

col1, col2 = st.columns(2)
with col1:
    kod = st.selectbox("Wybierz walutę", ["EUR", "USD", "CHF", "GBP"])
with col2:
    liczba_notowan = st.slider("Liczba notowań", min_value=10, max_value=93, value=30)

col3, col4 = st.columns(2)
with col3:
    okno_sma_wybrane = st.slider(
        "Długość SMA (notowania)",
        min_value=3,
        max_value=20,
        value=5,
        step=1,
    )
with col4:
    prog_alertu = st.slider(
        "Próg dużej zmiany (%)",
        min_value=0.5,
        max_value=10.0,
        value=2.0,
        step=0.5,
    )


@st.cache_data(ttl=3600)
def pobierz_kursy(waluta: str, top_count: int) -> pd.DataFrame:
    url = f"https://api.nbp.pl/api/exchangerates/rates/a/{waluta.lower()}/last/{top_count}/?format=json"
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    dane = response.json()["rates"]

    df = pd.DataFrame(dane)
    df["effectiveDate"] = pd.to_datetime(df["effectiveDate"])
    df = df.set_index("effectiveDate").sort_index()
    df = df[["mid"]].rename(columns={"mid": "Kurs (PLN)"})
    return df


def wyznacz_sygnal_trendu(df: pd.DataFrame, kolumna_trendu: str) -> tuple[str, str]:
    wazne = df.dropna(subset=["Kurs (PLN)", kolumna_trendu])
    if len(wazne) < 2:
        return "Brak wystarczających danych", "Za mało notowań do oceny przecięcia z linią trendu."

    prev_kurs = wazne["Kurs (PLN)"].iloc[-2]
    prev_trend = wazne[kolumna_trendu].iloc[-2]
    last_kurs = wazne["Kurs (PLN)"].iloc[-1]
    last_trend = wazne[kolumna_trendu].iloc[-1]

    if prev_kurs <= prev_trend and last_kurs > last_trend:
        return (
            "Przecięcie w górę (sygnał wzrostowy ↑)",
            f"Kurs ({last_kurs:.4f} PLN) przebił linię trendu {kolumna_trendu} ({last_trend:.4f} PLN) od dołu.",
        )
    if prev_kurs >= prev_trend and last_kurs < last_trend:
        return (
            "Przecięcie w dół (sygnał spadkowy ↓)",
            f"Kurs ({last_kurs:.4f} PLN) przebił linię trendu {kolumna_trendu} ({last_trend:.4f} PLN) od góry.",
        )
    if last_kurs > last_trend:
        return (
            "Kurs powyżej linii trendu (tendencja wzrostowa)",
            f"Ostatni kurs ({last_kurs:.4f} PLN) utrzymuje się powyżej {kolumna_trendu} ({last_trend:.4f} PLN).",
        )
    if last_kurs < last_trend:
        return (
            "Kurs poniżej linii trendu (tendencja spadkowa)",
            f"Ostatni kurs ({last_kurs:.4f} PLN) utrzymuje się poniżej {kolumna_trendu} ({last_trend:.4f} PLN).",
        )

    return (
        "Kurs na linii trendu",
        f"Ostatni kurs ({last_kurs:.4f} PLN) jest równy {kolumna_trendu} ({last_trend:.4f} PLN).",
    )


PODSUMOWANIA_RYNKOWE = [
    {
        "kierunek": "Wzrost EUR/PLN",
        "tytul": "Podwyżki stóp EBC i wyższa inflacja w strefie euro",
        "opis": "EBC podniósł w grudniu 2026 r. stopę depozytową do 2,75% i podniósł prognozę inflacji na 2027 r. do 3,1%, co wspiera euro.",
    },
    {
        "kierunek": "Spadek EUR/PLN",
        "tytul": "Możliwe podwyżki stóp NBP na początku 2027 r.",
        "opis": "Stopa NBP wynosi 3,75%, a oczekiwania na ewentualne zacieśnienie w I kwartale 2027 r. mogą wspierać złotego.",
    },
    {
        "kierunek": "Wzrost EUR/PLN",
        "tytul": "Jastrzębi Fed i wysoki indeks dolara",
        "opis": "Wyższe stopy w USA (4,00–4,25%) i mocny dolar podbijają zmienność na rynkach wschodzących, co często ciąży PLN.",
    },
    {
        "kierunek": "Spadek EUR/PLN",
        "tytul": "Scenariusz słabszego USD i stabilnych rynków akcji",
        "opis": "Część analityków zakłada, że osłabienie dolara i brak bessy na giełdach mogą sprowadzić EUR/PLN wyraźnie niżej w 2027 r.",
    },
    {
        "kierunek": "Wzrost EUR/PLN",
        "tytul": "Napięcia geopolityczne i koszty energii",
        "opis": "Niepewność geopolityczna oraz wahania cen surowców energetycznych podbijają premię za ryzyko w Europie.",
    },
    {
        "kierunek": "Wzrost EUR/PLN",
        "tytul": "Kwestie fiskalne i ratingowe w Polsce",
        "opis": "Obniżona perspektywa ratingu i wyzwania fiskalne mogą ograniczać napływ kapitału zagranicznego do złotego.",
    },
    {
        "kierunek": "Spadek EUR/PLN",
        "tytul": "Cofnięcie po listopadowym szczycie w okolicach 4,48 zł",
        "opis": "Po lokalnych szczytach z końca listopada 2026 r. notowania złagodziły w rejon 4,43–4,44 zł, pokazując opór podaży.",
    },
    {
        "kierunek": "Neutralne / mieszane",
        "tytul": "Rozbieżne prognozy banków i modeli na 2027 r.",
        "opis": "Prognozy instytucji i modeli rozciągają się od okolic 4,30–4,35 zł po poziomy powyżej 4,40 zł, co zapowiada wahania.",
    },
]

try:
    df = pobierz_kursy(kod, liczba_notowan)

    kurs_start = df["Kurs (PLN)"].iloc[0]
    kurs_koniec = df["Kurs (PLN)"].iloc[-1]
    zmiana_okres_pct = ((kurs_koniec - kurs_start) / kurs_start) * 100

    if len(df) >= 2:
        kurs_poprzedni = df["Kurs (PLN)"].iloc[-2]
        zmiana_ostatnia_pct = ((kurs_koniec - kurs_poprzedni) / kurs_poprzedni) * 100
    else:
        zmiana_ostatnia_pct = 0.0

    okno_sma = max(1, min(okno_sma_wybrane, len(df)))
    kol_trend = f"Trend (SMA {okno_sma})"
    df[kol_trend] = df["Kurs (PLN)"].rolling(window=okno_sma).mean()

    sygnal_tytul, sygnal_opis = wyznacz_sygnal_trendu(df, kol_trend)

    m1, m2, m3 = st.columns(3)
    m1.metric(
        label=f"Obecny kurs {kod}/PLN",
        value=f"{kurs_koniec:.4f} PLN",
        delta=f"{zmiana_okres_pct:+.2f}% w okresie",
    )
    m2.metric(
        label=kol_trend,
        value=f"{df[kol_trend].iloc[-1]:.4f} PLN",
    )
    m3.metric(
        label="Ostatnie notowanie",
        value=f"{zmiana_ostatnia_pct:+.2f}%",
        delta=f"próg: ±{prog_alertu:.1f}%",
        delta_color="off",
    )

    st.subheader("Sygnał trendu")
    if "wzrostowy" in sygnal_tytul.lower() or "powyżej" in sygnal_tytul.lower():
        st.success(f"**{sygnal_tytul}** — {sygnal_opis}")
    elif "spadkowy" in sygnal_tytul.lower() or "poniżej" in sygnal_tytul.lower():
        st.error(f"**{sygnal_tytul}** — {sygnal_opis}")
    else:
        st.info(f"**{sygnal_tytul}** — {sygnal_opis}")

    alert_okres = abs(zmiana_okres_pct) >= prog_alertu
    alert_ostatni = abs(zmiana_ostatnia_pct) >= prog_alertu

    if alert_okres or alert_ostatni:
        komunikaty = []
        if alert_okres:
            komunikaty.append(
                f"zmiana w okresie wynosi **{zmiana_okres_pct:+.2f}%** (próg: ±{prog_alertu:.1f}%)"
            )
        if alert_ostatni:
            komunikaty.append(
                f"zmiana z ostatniego notowania wynosi **{zmiana_ostatnia_pct:+.2f}%** (próg: ±{prog_alertu:.1f}%)"
            )
        st.warning("🚨 **Alert dużej zmiany kursu:** " + "; oraz ".join(komunikaty) + ".")
    else:
        st.caption(f"Brak alertów: żadna zmiana nie przekroczyła progu ±{prog_alertu:.1f}%.")

    st.subheader("Wykres: trend (zielony) i obecny kurs (niebieski)")
    st.line_chart(
        df,
        y=[kol_trend, "Kurs (PLN)"],
        color=["#16a34a", "#2563eb"],
    )

    st.subheader("Podsumowania z rynków światowych (EUR/PLN)")
    filtr = st.radio(
        "Filtruj sygnały rynkowe",
        ["Wszystkie", "Wzrost EUR/PLN", "Spadek EUR/PLN", "Neutralne / mieszane"],
        horizontal=True,
    )

    for item in PODSUMOWANIA_RYNKOWE:
        if filtr != "Wszystkie" and item["kierunek"] != filtr:
            continue
        if item["kierunek"] == "Wzrost EUR/PLN":
            st.info(f"📈 **Wzrost EUR/PLN — {item['tytul']}:** {item['opis']}")
        elif item["kierunek"] == "Spadek EUR/PLN":
            st.success(f"📉 **Spadek EUR/PLN — {item['tytul']}:** {item['opis']}")
        else:
            st.caption(f"⚖️ **{item['kierunek']} — {item['tytul']}:** {item['opis']}")

    with st.expander("Zobacz dane tabelaryczne"):
        st.dataframe(df.sort_index(ascending=False), use_container_width=True)

except requests.RequestException as exc:
    st.error(f"Nie udało się pobrać danych z API NBP: {exc}")