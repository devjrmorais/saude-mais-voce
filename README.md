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

## App Android instalável

O projeto Android fica em `mobile-android/`. Ele abre a aplicação publicada dentro de um WebView; assim, atualizações das telas web aparecem quando o app é aberto novamente, sem precisar instalar outro APK.

1. Publique a aplicação no Community Cloud usando o subdomínio `saude-mais-voce`.
2. O workflow **Build Android APK** compila o app ao enviar alterações da pasta `mobile-android/` para `main`.
3. No GitHub, abra **Actions**, escolha a execução mais recente e baixe o artefato `saude-mais-voce-android`.
4. No Android, permita a instalação do APK baixado e instale-o.

Se o subdomínio publicado for diferente, defina `APP_WEB_URL` em **Settings → Secrets and variables → Actions → Variables** antes de compilar.

## Limites deste MVP

- Use apenas os dados fictícios de demonstração. Não cadastre dados reais de pacientes.
- O banco SQLite e os arquivos enviados ficam no armazenamento local do ambiente e não são persistentes no Community Cloud; podem ser perdidos em reinicializações ou republicações.
- Para uso real, será necessário trocar o banco local e o armazenamento de arquivos por serviços persistentes e revisar segurança e privacidade.
