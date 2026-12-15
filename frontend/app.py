
import json
from urllib.request import urlopen
from urllib.error import URLError, HTTPError
from urllib.parse import urlencode
from datetime import date, timedelta

import pandas as pd
import streamlit as st


st.set_page_config(
    page_title="P36 - Dashboard des ventes",
    page_icon="📊",
    layout="wide"
)

API_URL = "http://127.0.0.1:8000"


@st.cache_data(ttl=30)
def get_data(endpoint):
    url = f"{API_URL}{endpoint}"

    with urlopen(url, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


st.title("📊 Dashboard - Analyse des ventes multi-magasins")
st.caption("Projet P36 | Analyse de 5000 commandes dans 10 magasins")

if st.sidebar.button("🔄 Actualiser les données"):
    st.cache_data.clear()

try:
    statistics = get_data("/statistics")
    stores = pd.DataFrame(get_data("/sales/stores"))
    days = pd.DataFrame(get_data("/sales/days"))
    statuses = pd.DataFrame(get_data("/sales/status"))
    payments = pd.DataFrame(get_data("/sales/payment"))
    store_list = get_data("/stores")

    st.sidebar.success("API connectée")

    st.subheader("Indicateurs généraux")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Nombre de commandes", f"{statistics['total_orders']:,}")
    col2.metric("Chiffre d'affaires", f"{statistics['total_revenue']:,.2f} DH")
    col3.metric("Moyenne par commande", f"{statistics['average_order']:,.2f} DH")
    col4.metric("Nombre de magasins", statistics["total_stores"])

    st.divider()

    st.subheader("Ventes par magasin")

    if not stores.empty:
        col1, col2 = st.columns(2)

        with col1:
            st.write("Chiffre d'affaires par magasin")
            st.bar_chart(stores.set_index("store_id")["total_revenue"])

        with col2:
            st.write("Nombre de commandes par magasin")
            st.bar_chart(stores.set_index("store_id")["total_orders"])

        st.dataframe(stores, use_container_width=True)

    st.divider()

    st.subheader("Évolution des ventes par jour")

    if not days.empty:
        days["order_date"] = pd.to_datetime(days["order_date"])
        days = days.sort_values("order_date")

        st.line_chart(days.set_index("order_date")["total_revenue"])
        st.dataframe(days, use_container_width=True)

    st.divider()

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Commandes par statut")

        if not statuses.empty:
            st.bar_chart(statuses.set_index("status")["total_orders"])
            st.dataframe(statuses, use_container_width=True)

    with col2:
        st.subheader("Commandes par mode de paiement")

        if not payments.empty:
            st.bar_chart(payments.set_index("payment_method")["total_orders"])
            st.dataframe(payments, use_container_width=True)

    st.divider()

    st.header("🔎 Recherche et historique des commandes")

    store_options = {
        "Tous les magasins": None
    }

    for store in store_list:
        label = f"{store['store_id']} - {store['name']} ({store['city']})"
        store_options[label] = store["store_id"]

    selected_store = st.selectbox(
        "Choisir un magasin",
        list(store_options.keys())
    )

    col1, col2 = st.columns(2)

    with col1:
        start_date = st.date_input(
            "Date de début",
            value=date.today() - timedelta(days=30)
        )

    with col2:
        end_date = st.date_input(
            "Date de fin",
            value=date.today()
        )

    if start_date > end_date:
        st.error("La date de début doit être antérieure à la date de fin.")

    elif st.button("🔍 Rechercher les commandes"):
        params = {
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat()
        }

        if store_options[selected_store]:
            params["store_id"] = store_options[selected_store]

        endpoint = "/orders?" + urlencode(params)

        with st.spinner("Chargement des commandes..."):
            orders = pd.DataFrame(get_data(endpoint))

        if orders.empty:
            st.warning("Aucune commande trouvée pour ces critères.")

        else:
            orders["order_ts"] = pd.to_datetime(orders["order_ts"])
            orders = orders.sort_values(
                "order_ts",
                ascending=False
            )

            st.success(f"{len(orders)} commandes trouvées")

            col1, col2 = st.columns(2)

            col1.metric("Nombre de commandes", len(orders))
            col2.metric(
                "Chiffre d'affaires",
                f"{orders['total_amount'].sum():,.2f} DH"
            )

            st.subheader("Historique chronologique")

            display_orders = orders.copy()
            display_orders["order_ts"] = display_orders["order_ts"].dt.strftime(
                "%Y-%m-%d %H:%M:%S"
            )

            st.dataframe(
                display_orders,
                use_container_width=True,
                hide_index=True
            )

            csv_data = orders.to_csv(
                index=False
            ).encode("utf-8-sig")

            st.download_button(
                label="📥 Télécharger les commandes en CSV",
                data=csv_data,
                file_name="historique_commandes.csv",
                mime="text/csv"
            )

except (URLError, HTTPError, TimeoutError, ValueError, KeyError) as error:
    st.sidebar.error("API non connectée")
    st.error("Impossible de récupérer les données depuis FastAPI.")
    st.warning(
        "Vérifie que le serveur FastAPI fonctionne sur le port 8000."
    )
    st.code(str(error))

