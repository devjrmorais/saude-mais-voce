# Saúde + Você — MVP de demonstração

Aplicação Streamlit para demonstração dos fluxos de paciente, médico e administrador. Os cadastros de demonstração são fictícios.

## Executar localmente

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

## Publicar gratuitamente

1. Entre em [share.streamlit.io](https://share.streamlit.io/) usando a conta GitHub que tem acesso ao repositório.
2. Selecione **Create app** e depois **Deploy an app**.
3. Escolha `devjrmorais/saude-mais-voce`, branch `main` e arquivo `app.py`.
4. Clique em **Deploy**. O serviço mostrará o endereço público terminado em `streamlit.app`.

## Abrir no celular

Abra o endereço público no Chrome (Android) ou Safari (iPhone) e use o menu do navegador para **Adicionar à tela inicial**. Isso cria um atalho instalável para a versão web; não é um APK publicado em loja.

Quando uma atualização for enviada à branch `main` do GitHub, o Community Cloud redeploya a aplicação. No celular, feche e abra o atalho novamente ou atualize a página para carregar a versão nova.

## Limites deste MVP

- Use apenas os dados fictícios de demonstração. Não cadastre dados reais de pacientes.
- O banco SQLite e os arquivos enviados ficam no armazenamento local do ambiente e não são persistentes no Community Cloud; podem ser perdidos em reinicializações ou republicações.
- Para uso real, será necessário trocar o banco local e o armazenamento de arquivos por serviços persistentes e revisar segurança e privacidade.
