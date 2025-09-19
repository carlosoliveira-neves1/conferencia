import streamlit as st
import pandas as pd

st.set_page_config(page_title="Conferência de DAVs x Vendas Fechadas", layout="wide")

st.title("Conferência de DAVs x Vendas Fechadas")
st.caption(
    "• Cruzamento diário pelo **nº da venda**  • Validação de **valores**  • "
    "Resumo **por vendedor**  • **Dashboards** operacionais"
)

uploaded_mov = st.file_uploader("Upload Movimento Diário", type=["xlsx"], key="mov")
uploaded_vendas = st.file_uploader("Upload Minhas Vendas", type=["xlsx"], key="vendas")

if uploaded_mov and uploaded_vendas:
    try:
        df_mov = pd.read_excel(uploaded_mov, engine="openpyxl")
        df_vendas = pd.read_excel(uploaded_vendas, engine="openpyxl")

        # Normalização básica
        if "Vendedor" in df_mov.columns:
            df_mov["vendedor_codigo"] = df_mov["Vendedor"].str.extract(r"(\d+)").astype(int)
            df_mov["vendedor_nome"] = df_mov["Vendedor"].str.replace(r"^\d+\s*-\s*", "", regex=True).str.strip()

        # Filtro de vendedores
        vendedores_unicos = (
            df_mov[["vendedor_codigo", "vendedor_nome"]]
            .drop_duplicates()
            .sort_values("vendedor_nome", kind="stable")
        )
        vendedores_opts = [
            f"{int(cod)} - {nome}" for cod, nome in vendedores_unicos.to_numpy()
        ]
        sel_vendedores_lbl = st.multiselect(
            "Filtrar vendedor(es)",
            options=vendedores_opts,
            default=vendedores_opts,
            help="Por padrão, todos os vendedores estão selecionados."
        )
        sel_codigos = {int(lbl.split(" - ", 1)[0]) for lbl in sel_vendedores_lbl}
        df_mov_filtrado = df_mov[df_mov["vendedor_codigo"].isin(sel_codigos)]

        # KPIs
        qtd_vendas = df_vendas.shape[0]
        qtd_mov = df_mov_filtrado.shape[0]
        ticket_vendas = df_vendas["valor"].mean() if "valor" in df_vendas else 0
        ticket_mov = df_mov_filtrado["Valor do documento"].mean() if "Valor do documento" in df_mov_filtrado else 0

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Qtd Vendas (Vendas)", qtd_vendas)
        col2.metric("Qtd Vendas (Movimento)", qtd_mov)
        col3.metric("Ticket Médio (Vendas)", f"{ticket_vendas:.2f}")
        col4.metric("Ticket Médio (Mov.)", f"{ticket_mov:.2f}")

        st.subheader("Resumo por Vendedor (Movimento Diário)")
        if "Valor do documento" in df_mov_filtrado.columns and "Doc/Emp" in df_mov_filtrado.columns:
            resumo_vend = (
                df_mov_filtrado.groupby(["vendedor_codigo", "vendedor_nome"], as_index=False)
                .agg(
                    qtd_vendas=("Doc/Emp", "count"),
                    total_mov=("Valor do documento", "sum"),
                )
                .assign(ticket_medio_mov=lambda d: d["total_mov"] / d["qtd_vendas"].replace(0, 1))
            )
            st.dataframe(resumo_vend, use_container_width=True)
        else:
            st.warning("As colunas esperadas ('Doc/Emp' e 'Valor do documento') não foram encontradas.")

    except Exception as e:
        st.error(f"Erro ao processar as planilhas: {e}")
else:
    st.info("Faça upload das duas planilhas para iniciar a análise.")
