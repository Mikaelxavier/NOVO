import streamlit as st
import pandas as pd
import plotly.express as px
import io
from datetime import date, datetime
from supabase import create_client

st.set_page_config(page_title="Controle Uber - Pro", page_icon="🚗", layout="wide")

# --- Supabase connection ---
SUPABASE_URL = None
SUPABASE_KEY = None
supabase = None
try:
    SUPABASE_URL = st.secrets["SUPABASE_URL"]
    SUPABASE_KEY = st.secrets["SUPABASE_KEY"]
    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
except Exception:
    st.info("Para conectar ao banco online: adicione SUPABASE_URL e SUPABASE_KEY em Settings → Secrets no Streamlit Cloud. O app ainda funciona em modo local (sem salvar online).")

# --- utils ---
def fetch_transactions(user_id):
    if supabase:
        res = supabase.table("transactions").select("*").eq("user_id", user_id).order("data", desc=False).execute()
        data = res.data or []
        df = pd.DataFrame(data)
        if not df.empty:
            df["data"] = pd.to_datetime(df["data"]).dt.date
        return df
    else:
        return pd.DataFrame(st.session_state.get("transactions", []))

def insert_transaction(user_id, tipo, valor, descricao, data):
    if supabase:
        supabase.table("transactions").insert({
            "user_id": user_id,
            "tipo": tipo,
            "valor": float(valor),
            "descricao": descricao,
            "data": str(data)
        }).execute()
    else:
        lst = st.session_state.setdefault("transactions", [])
        lst.append({"user_id": user_id, "tipo": tipo, "valor": float(valor), "descricao": descricao, "data": data})

def update_transaction(row_id, tipo, valor, descricao, data):
    if supabase:
        supabase.table("transactions").update({
            "tipo": tipo, "valor": float(valor), "descricao": descricao, "data": str(data)
        }).eq("id", row_id).execute()
    else:
        lst = st.session_state.get("transactions", [])
        for r in lst:
            if r.get("id") == row_id:
                r.update({"tipo": tipo, "valor": float(valor), "descricao": descricao, "data": data})

def delete_transaction(row_id):
    if supabase:
        supabase.table("transactions").delete().eq("id", row_id).execute()
    else:
        lst = st.session_state.get("transactions", [])
        st.session_state["transactions"] = [r for r in lst if r.get("id") != row_id]

def fetch_meta(user_id):
    if supabase:
        res = supabase.table("metas").select("*").eq("user_id", user_id).execute()
        if res.data and len(res.data)>0:
            return res.data[0]
        return None
    else:
        return st.session_state.get("meta", None)

def upsert_meta(user_id, daily, weekly, monthly):
    if supabase:
        res = supabase.table("metas").select("*").eq("user_id", user_id).execute()
        if res.data and len(res.data)>0:
            supabase.table("metas").update({"daily": daily, "weekly": weekly, "monthly": monthly}).eq("user_id", user_id).execute()
        else:
            supabase.table("metas").insert({"user_id": user_id, "daily": daily, "weekly": weekly, "monthly": monthly}).execute()
    else:
        st.session_state["meta"] = {"user_id": user_id, "daily": daily, "weekly": weekly, "monthly": monthly}

# --- UI ---
st.image("logo.png", width=96)
st.title("Controle Uber - Pro")

with st.sidebar:
    st.header("Conta")
    user_id = st.text_input("Seu ID (email ou apelido)", value=st.session_state.get("user_id","me"))
    st.session_state["user_id"] = user_id
    st.markdown("---")
    page = st.radio("Navegação", ["Início","Ganhos","Gastos","Metas","Gráficos","Histórico","Exportar","Config"])

# Home
if page == "Início":
    st.header("Dashboard")
    df = fetch_transactions(user_id)
    if df.empty:
        st.info("Nenhum registro. Use as abas Ganhos/Gastos para adicionar.")
    else:
        ganhos = df[df["tipo"]=="Ganho"]["valor"].sum()
        gastos = df[df["tipo"]=="Gasto"]["valor"].sum()
        saldo = ganhos - gastos
        st.metric("Ganhos totais", f"R$ {ganhos:,.2f}")
        st.metric("Gastos totais", f"R$ {gastos:,.2f}")
        st.metric("Saldo", f"R$ {saldo:,.2f}")

        meta = fetch_meta(user_id)
        if meta:
            daily = float(meta.get("daily") or 0)
            ganhos_hoje = df[df["data"]==date.today()]
            ganhos_hoje = ganhos_hoje[ganhos_hoje["tipo"]=="Ganho"]["valor"].sum() if not ganhos_hoje.empty else 0.0
            faltando = daily - ganhos_hoje
            progress = min(ganhos_hoje/daily if daily>0 else 0, 1.0)
            st.write(f"Meta diária: R$ {daily:,.2f} — Ganhos hoje: R$ {ganhos_hoje:,.2f}")
            st.progress(progress)

# Ganhos
elif page == "Ganhos":
    st.header("Adicionar Ganho")
    with st.form("form_ganho", clear_on_submit=True):
        valor = st.number_input("Valor (R$)", min_value=0.0, format="%.2f")
        descricao = st.text_input("Descrição (opcional)")
        data_in = st.date_input("Data", value=date.today())
        submit = st.form_submit_button("Salvar Ganho")
        if submit:
            insert_transaction(user_id, "Ganho", valor, descricao, data_in)
            st.success("Ganho salvo!")

    st.markdown("---")
    st.subheader("Últimos ganhos")
    df = fetch_transactions(user_id)
    if not df.empty:
        df_g = df[df["tipo"]=="Ganho"].sort_values("data", ascending=False)
        st.dataframe(df_g)

# Gastos
elif page == "Gastos":
    st.header("Adicionar Gasto")
    with st.form("form_gasto", clear_on_submit=True):
        valor = st.number_input("Valor (R$)", min_value=0.0, format="%.2f")
        descricao = st.text_input("Descrição (opcional)")
        data_in = st.date_input("Data", value=date.today())
        submit = st.form_submit_button("Salvar Gasto")
        if submit:
            insert_transaction(user_id, "Gasto", valor, descricao, data_in)
            st.success("Gasto salvo!")

    st.markdown("---")
    st.subheader("Últimos gastos")
    df = fetch_transactions(user_id)
    if not df.empty:
        df_g = df[df["tipo"]=="Gasto"].sort_values("data", ascending=False)
        st.dataframe(df_g)

# Metas
elif page == "Metas":
    st.header("Metas (diária / semanal / mensal)")
    current = fetch_meta(user_id) or {}
    daily = float(current.get("daily") or 0) if current else 0.0
    weekly = float(current.get("weekly") or 0) if current else 0.0
    monthly = float(current.get("monthly") or 0) if current else 0.0

    with st.form("form_meta"):
        nd = st.number_input("Meta diária (R$)", value=daily, format="%.2f")
        nw = st.number_input("Meta semanal (R$)", value=weekly, format="%.2f")
        nm = st.number_input("Meta mensal (R$)", value=monthly, format="%.2f")
        if st.form_submit_button("Salvar metas"):
            upsert_meta(user_id, nd, nw, nm)
            st.success("Metas atualizadas!")

    # mostrar progresso simples
    df = fetch_transactions(user_id)
    if not df.empty and current:
        ganhos_hoje = df[(df["data"]==date.today()) & (df["tipo"]=="Ganho")]["valor"].sum()
        st.write(f"Ganhos hoje: R$ {ganhos_hoje:,.2f} / Meta diária: R$ {nd:,.2f}")

# Gráficos
elif page == "Gráficos":
    st.header("Gráficos")
    df = fetch_transactions(user_id)
    if df.empty:
        st.info("Nenhum dado para gráficos.")
    else:
        resumo = df.groupby("tipo")["valor"].sum().reset_index()
        fig1 = px.pie(resumo, names="tipo", values="valor", hole=0.5,
                      color_discrete_map={"Ganho":"#2ecc71","Gasto":"#e74c3c"})
        st.subheader("Ganhos vs Gastos (donut)")
        st.plotly_chart(fig1, use_container_width=True)

        dfb = df.groupby("data").sum().reset_index()
        fig2 = px.bar(df, x="data", y="valor", color="tipo",
                    color_discrete_map={"Ganho":"#2ecc71","Gasto":"#e74c3c"}, barmode="group")
        st.subheader("Evolução (por data)")
        st.plotly_chart(fig2, use_container_width=True)

# Histórico (editar / excluir)
elif page == "Histórico":
    st.header("Histórico - editar / excluir")
    df = fetch_transactions(user_id)
    if df.empty:
        st.info("Nenhum registro.")
    else:
        st.dataframe(df)
        ids = df["id"].tolist() if "id" in df.columns else []
        choice = st.selectbox("Escolha o ID para editar/excluir", options=ids)
        if choice:
            row = df[df["id"]==choice].iloc[0].to_dict()
            with st.form("edit_form"):
                t = st.selectbox("Tipo", ["Ganho","Gasto"], index=0 if row["tipo"]=="Ganho" else 1)
                v = st.number_input("Valor", value=float(row["valor"]))
                d = st.text_input("Descrição", value=row.get("descricao",""))
                dt_in = st.date_input("Data", value=pd.to_datetime(row["data"]).date())
                if st.form_submit_button("Salvar alterações"):
                    update_transaction(choice, t, v, d, dt_in)
                    st.success("Alterado com sucesso!")
                if st.form_submit_button("Excluir registro"):
                    delete_transaction(choice)
                    st.warning("Registro excluído.")

# Exportar
elif page == "Exportar":
    st.header("Exportar dados")
    df = fetch_transactions(user_id)
    if df.empty:
        st.info("Nenhum dado para exportar.")
    else:
        to_excel = io.BytesIO()
        df.to_excel(to_excel, index=False)
        to_excel.seek(0)
        st.download_button("📥 Baixar Excel", data=to_excel, file_name="lancamentos.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

# Config
elif page == "Config":
    st.header("Configurações rápidas")
    st.markdown("- As chaves do Supabase devem ser definidas em **Settings → Secrets** (SUPABASE_URL e SUPABASE_KEY).")
    st.markdown("- Antes de usar, crie as tabelas no Supabase com o SQL fornecido no README.")
