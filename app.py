import streamlit as st
import qrcode
from io import BytesIO
import base64
import os
import database as db

def encontrar_logo():
    for nome_arquivo in ["logo.png", "Vector_2.png", "Vector.png"]:
        if os.path.exists(nome_arquivo):
            return nome_arquivo
    return None

caminho_logo = encontrar_logo()
icone_pagina = caminho_logo if caminho_logo else "🛡️"

st.set_page_config(page_title="MedPass - Ficha Clínica de Emergência", page_icon=icone_pagina, layout="centered")
db.inicializar_banco()

st.markdown("""
<style>
    .stApp {
        background-color: #ffffff;
        color: #1f2924;
    }
    .header-medpass {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding-top: 10px;
        padding-bottom: 10px;
    }
    .logo-linha {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 10px;
    }
    .logo-linha h1 {
        color: #1f2924;
        font-size: 28px;
        margin: 0;
        padding: 0;
    }
    .header-medpass p {
        color: #6b7280;
        font-size: 15px;
        margin-top: 6px;
    }
    .topo-interno {
        display: flex;
        align-items: center;
        gap: 10px;
    }
    .stButton > button, .stFormSubmitButton > button {
        background-color: #6fbc9a !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 25px !important;
        padding: 10px 24px !important;
        font-weight: 600 !important;
    }
    .stButton > button:hover, .stFormSubmitButton > button:hover {
        background-color: #5ca685 !important;
        color: #ffffff !important;
    }
    .badge-sangue {
        background-color: #6fbc9a;
        color: #ffffff;
        padding: 6px 14px;
        border-radius: 20px;
        font-weight: bold;
        display: inline-block;
    }
    .alerta-emergencia {
        background-color: #e8f5ef;
        border-left: 5px solid #6fbc9a;
        padding: 16px;
        border-radius: 10px;
        margin-bottom: 15px;
        color: #1f2924;
    }
</style>
""", unsafe_allow_html=True)

def obter_img_logo_html(largura=32):
    logo_atual = encontrar_logo()
    if logo_atual:
        with open(logo_atual, "rb") as f:
            img_b64 = base64.b64encode(f.read()).decode()
        return f'<img src="data:image/png;base64,{img_b64}" width="{largura}" style="display:block;">'
    return '<span style="font-size:28px;">🛡️</span>'

def exibir_cabecalho(subtitulo: str):
    icone_html = obter_img_logo_html(32)
    st.markdown(f"""
    <div class="header-medpass">
        <div class="logo-linha">
            {icone_html}
            <h1>MedPass</h1>
        </div>
        <p>{subtitulo}</p>
    </div>
    """, unsafe_allow_html=True)

def gerar_qr_bytes(url: str) -> bytes:
    qr = qrcode.QRCode(version=1, box_size=8, border=2)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#1f2924", back_color="white")
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()

query_params = st.query_params
token_url = query_params.get("token", None)

if token_url:
    exibir_cabecalho("Acesso de emergência")
    ficha_publica = db.buscar_ficha_por_token(token_url)

    if not ficha_publica:
        st.error("Ficha indisponível. Este registro clínico foi excluído ou o link é inválido.")
        if st.button("Voltar para o login do sistema"):
            st.query_params.clear()
            st.rerun()
        st.stop()

    chave_desbloqueio = f"desbloqueado_{token_url}"
    if chave_desbloqueio not in st.session_state:
        st.session_state[chave_desbloqueio] = False

    if not st.session_state[chave_desbloqueio]:
        st.info("Digite a senha impressa no crachá para liberar a ficha clínica.")
        with st.form("form_pin_publico"):
            pin_digitado = st.text_input("Senha pública do crachá", type="password", placeholder="Ex: 4829")
            btn_liberar = st.form_submit_button("Visualizar ficha", use_container_width=True)

            if btn_liberar:
                if db.validar_senha_publica(token_url, pin_digitado):
                    st.session_state[chave_desbloqueio] = True
                    st.rerun()
                else:
                    st.error("Senha pública incorreta. Verifique o código impresso no crachá.")
    else:
        st.markdown(f"""
        <div class="alerta-emergencia">
            <h3 style="margin:0; color:#1f2924;">{ficha_publica['nome']} {ficha_publica['sobrenome']}</h3>
            <p style="margin:4px 0 10px 0; color:#4b5563;">Sexo: {ficha_publica['sexo']} | Atualizado em: {ficha_publica['atualizado_em']}</p>
            <span class="badge-sangue">Tipo sanguíneo: {ficha_publica['tipo_sanguineo']}</span>
        </div>
        """, unsafe_allow_html=True)

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("#### Alergias")
            if ficha_publica["alergias"]:
                for a in ficha_publica["alergias"]:
                    st.warning(f"• {a}")
            else:
                st.write("Nenhuma alergia registrada.")

            st.markdown("#### Doenças preexistentes")
            if ficha_publica["doencas"]:
                for d in ficha_publica["doencas"]:
                    st.write(f"• {d}")
            else:
                st.write("Nenhuma registrada.")

        with col2:
            st.markdown("#### Medicamentos em uso")
            if ficha_publica["medicamentos"]:
                for m in ficha_publica["medicamentos"]:
                    st.write(f"• {m}")
            else:
                st.write("Nenhum medicamento registrado.")

            st.markdown("#### Cirurgias realizadas")
            if ficha_publica["cirurgias"]:
                for c in ficha_publica["cirurgias"]:
                    st.write(f"• {c}")
            else:
                st.write("Nenhuma registrada.")

        st.markdown("---")
        st.markdown("#### Contatos de emergência")
        if ficha_publica["contatos"]:
            for ct in ficha_publica["contatos"]:
                st.success(f"**{ct['nome']}** ({ct['parentesco']}) — Telefone: **{ct['telefone']}**")
        else:
            st.write("Nenhum contato cadastrado.")

        if st.button("Bloquear tela novamente"):
            st.session_state[chave_desbloqueio] = False
            st.rerun()

    st.stop()

if "usuario" not in st.session_state:
    st.session_state.usuario = None

if st.session_state.usuario is None:
    exibir_cabecalho("Gerencie sua ficha clínica de emergência.")

    aba_login, aba_cadastro = st.tabs(["Entrar na conta", "Criar cadastro"])

    with aba_login:
        with st.form("form_login"):
            email_login = st.text_input("E-mail", placeholder="exemplo@gmail.com")
            senha_login = st.text_input("Senha", type="password", placeholder="••••••••")
            entrar = st.form_submit_button("Entrar no MedPass", use_container_width=True)

            if entrar:
                user = db.autenticar_usuario(email_login, senha_login)
                if user:
                    st.session_state.usuario = user
                    st.rerun()
                else:
                    st.error("E-mail ou senha inválidos.")

    with aba_cadastro:
        with st.form("form_cadastro"):
            nome_cad = st.text_input("Nome completo", placeholder="Seu nome")
            email_cad = st.text_input("E-mail", placeholder="exemplo@gmail.com")
            senha_cad = st.text_input("Senha (mínimo 8 caracteres)", type="password", placeholder="••••••••")
            cadastrar = st.form_submit_button("Criar cadastro", use_container_width=True)

            if cadastrar:
                if not nome_cad.strip() or not email_cad.strip():
                    st.warning("Preencha nome e e-mail.")
                elif len(senha_cad) < 8:
                    st.warning("A senha deve ter pelo menos 8 caracteres.")
                else:
                    ok, msg = db.cadastrar_usuario(nome_cad, email_cad, senha_cad)
                    if ok:
                        st.success(msg + " Acesse a aba 'Entrar na conta'.")
                    else:
                        st.error(msg)
else:
    user = st.session_state.usuario
    icone_pequeno = obter_img_logo_html(26)
    col_topo1, col_topo2 = st.columns([4, 1])
    with col_topo1:
        st.markdown(f"""
        <div class="topo-interno">
            {icone_pequeno}
            <h3 style="margin:0;">Olá, {user['nome']}!</h3>
        </div>
        """, unsafe_allow_html=True)
    with col_topo2:
        if st.button("Sair"):
            st.session_state.usuario = None
            st.rerun()

    ficha_atual = db.buscar_ficha_por_usuario(user["id"])

    aba_painel, aba_formulario, aba_excluir = st.tabs(["Cartão e QR Code", "Minha ficha clínica", "Excluir registro"])

    with aba_painel:
        if not ficha_atual:
            st.info("Você ainda não preencheu sua ficha clínica. Acesse a aba 'Minha ficha clínica' para cadastrar.")
        else:
            st.subheader("Cartão para crachá")
            base_url = "https://medpass-luana.streamlit.app"
            link_publico = f"{base_url}/?token={ficha_atual['token_publico']}"
            pin_exibicao = st.session_state.get("ultimo_pin", "•••• (definido no cadastro)")

            with st.container(border=True):
                c1, c2 = st.columns([1, 2])
                with c1:
                    qr_bytes = gerar_qr_bytes(link_publico)
                    st.image(qr_bytes, caption="QR Code Público", width=160)
                with c2:
                    st.markdown("#### MedPass — Emergência")
                    st.write(f"**Trabalhador:** {ficha_atual['nome']} {ficha_atual['sobrenome']}")
                    st.write(f"**Tipo sanguíneo:** {ficha_atual['tipo_sanguineo']}")
                    st.write(f"**Senha de acesso:** `{pin_exibicao}`")
                    st.caption("Recorte este cartão e cole no verso do crachá.")

            col_b1, col_b2 = st.columns(2)
            with col_b1:
                st.download_button(
                    label="Baixar QR Code (PNG)",
                    data=qr_bytes,
                    file_name="medpass_qrcode.png",
                    mime="image/png",
                    use_container_width=True
                )
            with col_b2:
                st.markdown(f"[Abrir tela pública de emergência em nova aba]({link_publico})")

    with aba_formulario:
        st.subheader("Cadastro da ficha clínica")
        with st.form("form_ficha"):
            col_n1, col_n2 = st.columns(2)
            with col_n1:
                nome_f = st.text_input("Nome *", value=ficha_atual["nome"] if ficha_atual else user["nome"].split()[0])
            with col_n2:
                sobrenome_f = st.text_input("Sobrenome *", value=ficha_atual["sobrenome"] if ficha_atual else "")

            col_s1, col_s2 = st.columns(2)
            opcoes_sexo = ["Feminino", "Masculino", "Outro"]
            idx_sexo = opcoes_sexo.index(ficha_atual["sexo"]) if ficha_atual and ficha_atual["sexo"] in opcoes_sexo else 0
            with col_s1:
                sexo_f = st.selectbox("Sexo *", opcoes_sexo, index=idx_sexo)

            opcoes_sangue = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
            idx_sangue = opcoes_sangue.index(ficha_atual["tipo_sanguineo"]) if ficha_atual and ficha_atual["tipo_sanguineo"] in opcoes_sangue else 6
            with col_s2:
                sangue_f = st.selectbox("Tipo sanguíneo *", opcoes_sangue, index=idx_sangue)

            senha_pub = st.text_input(
                "Senha pública para o crachá (ex: 4 dígitos) *",
                type="password",
                placeholder="Digite a senha que ficará impressa ao lado do QR Code"
            )

            st.caption("Para múltiplos itens, separe por vírgula (ex: Penicilina, Dipirona).")
            alergias_txt = st.text_input("Alergias", value=", ".join(ficha_atual["alergias"]) if ficha_atual else "")
            medicamentos_txt = st.text_input("Medicamentos em uso", value=", ".join(ficha_atual["medicamentos"]) if ficha_atual else "")
            doencas_txt = st.text_input("Doenças preexistentes", value=", ".join(ficha_atual["doencas"]) if ficha_atual else "")
            cirurgias_txt = st.text_input("Cirurgias já realizadas", value=", ".join(ficha_atual["cirurgias"]) if ficha_atual else "")

            st.markdown("#### Contato de emergência *")
            c_atual = ficha_atual["contatos"][0] if (ficha_atual and ficha_atual["contatos"]) else {"nome": "", "telefone": "", "parentesco": ""}
            cc1, cc2, cc3 = st.columns(3)
            with cc1:
                c_nome = st.text_input("Nome *", value=c_atual["nome"])
            with cc2:
                c_tel = st.text_input("Telefone *", value=c_atual["telefone"], placeholder="(51) 99999-0000")
            with cc3:
                c_par = st.text_input("Parentesco *", value=c_atual["parentesco"], placeholder="Mãe, Cônjuge")

            salvar = st.form_submit_button("Salvar ficha e gerar QR code", use_container_width=True)

            if salvar:
                if not nome_f.strip() or not sobrenome_f.strip() or not senha_pub.strip() or not c_nome.strip() or not c_tel.strip():
                    st.error("Preencha todos os campos obrigatórios marcados com *.")
                else:
                    db.salvar_ficha_completa(
                        usuario_id=user["id"],
                        nome=nome_f.strip(),
                        sobrenome=sobrenome_f.strip(),
                        sexo=sexo_f,
                        tipo_sanguineo=sangue_f,
                        senha_publica=senha_pub.strip(),
                        lista_alergias=alergias_txt.split(","),
                        lista_medicamentos=medicamentos_txt.split(","),
                        lista_doencas=doencas_txt.split(","),
                        lista_cirurgias=cirurgias_txt.split(","),
                        lista_contatos=[{"nome": c_nome, "telefone": c_tel, "parentesco": c_par or "Familiar"}]
                    )
                    st.session_state["ultimo_pin"] = senha_pub.strip()
                    st.success("Ficha clínica salva com sucesso! Veja seu cartão na primeira aba.")
                    st.rerun()

    with aba_excluir:
        st.subheader("Excluir ficha clínica")
        if not ficha_atual:
            st.write("Nenhuma ficha clínica ativa para excluir.")
        else:
            st.warning("Atenção: ao excluir sua ficha, todos os seus dados médicos serão removidos e o QR Code impresso no seu crachá deixará de funcionar imediatamente.")
            confirmar = st.checkbox("Confirmo que desejo excluir permanentemente minha ficha clínica.")
            if st.button("Excluir minha ficha agora", disabled=not confirmar):
                db.excluir_ficha_usuario(user["id"])
                st.session_state.pop("ultimo_pin", None)
                st.success("Ficha clínica excluída com sucesso. O link antigo já está bloqueado.")
                st.rerun()