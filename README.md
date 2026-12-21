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

## Videochamada JaaS

As salas de teleconsulta usam Jitsi as a Service (JaaS). O plano Developer gratuito inclui até 25 usuários ativos no mês. O administrador ou o médico pode criar uma sala exclusiva ao confirmar a consulta; o paciente só recebe acesso depois que a sala existe. Quem criou a sala precisa entrar como moderador primeiro; o paciente pode manter a tela de espera aberta até isso ocorrer. O sistema assina tokens limitados à sala por uma hora para cada participante. [Planos JaaS](https://cpaas.8x8.com/en/pricing/jitsi-as-a-service-pricing/)

1. Crie uma conta em [JaaS](https://jaas.8x8.vc/) e uma aplicação.
2. Em **API Keys**, crie uma chave e salve a chave privada. O JaaS não guarda a chave privada para recuperação.
3. No painel do app no Streamlit Community Cloud, abra **Settings → Secrets** e cole os valores abaixo, substituindo os exemplos pelos seus:

```toml
[jaas]
app_id = "vpaas-magic-cookie-SEU_APP_ID"
key_id = "vpaas-magic-cookie-SEU_APP_ID/SEU_KEY_ID"
private_key = """-----BEGIN PRIVATE KEY-----
SUA_CHAVE_PRIVADA_PEM
-----END PRIVATE KEY-----"""
```

4. Salve os Secrets e reinicie o app pelo painel do Community Cloud. A chave privada fica apenas nos Secrets, nunca no GitHub.

As consultas confirmadas passam a mostrar **Entrar na videochamada** para paciente e médico. A sala abre no navegador do celular, que solicita acesso à câmera e ao microfone. Gravação e transcrição não são habilitadas pelo MVP.

## Especialidades médicas

O cadastro de médicos e o filtro de busca do paciente usam a lista de 55 especialidades reconhecidas na Lista A da Resolução CFM nº 2.472/2026. A relação é mantida na tabela `especialidades_medicas` durante a inicialização do banco. As áreas de atuação da Lista B são uma classificação separada e não aparecem como especialidades.

## Limites deste MVP

- Use apenas os dados fictícios de demonstração. Não cadastre dados reais de pacientes.
- O banco SQLite e os arquivos enviados ficam no armazenamento local do ambiente e não são persistentes no Community Cloud; podem ser perdidos em reinicializações ou republicações.
- Para uso real, será necessário trocar o banco local e o armazenamento de arquivos por serviços persistentes e revisar segurança e privacidade.
