# Etapa 08 | Preparação para Render Free

**Preparado, não hospedado.** O [Blueprint](../render.yaml) descreve um serviço web Docker Free, sem disco, banco, grupos de segredos ou gatilho automático de deploy. Adicionar o arquivo ao Git não cria recursos. Confirmar a criação pelo painel pode iniciar o primeiro deploy mesmo com `autoDeployTrigger: "off"`. O Blueprint ainda aponta para `feat/customer-churn-v3`: integrar o PR em `main` não troca essa origem nem cria um serviço. Não apague a branch enquanto ela for referência de um serviço futuro; alinhe a origem e o commit separadamente, com autorização.

## Validação reproduzível em loopback

Na raiz do repositório, com as dependências instaladas:

```sh
CHURN_PUBLIC_DEMO=0 python -m pytest -q
python scripts/check_public_local.py
docker build -t churn-intelligence:v3 .
docker run --rm --name churn-v3-local --memory=512m --memory-swap=512m \
  -e OPENBLAS_NUM_THREADS=1 -e OMP_NUM_THREADS=1 -e MKL_NUM_THREADS=1 \
  -p 127.0.0.1:8765:8000 churn-intelligence:v3
# Em outro terminal, uma única vez por contêiner recém-iniciado:
python scripts/check_public_local.py --port 8765
```

A suíte Python usa o dataset reproduzível (`python scripts/download_data.py`). O teste HTTP usa apenas exemplos fictícios. Ele valida a raiz (307 para `/demo`), o health com modelo carregado, os recursos da demo, os contratos de previsão, o lote de 100, o ocultamento de `/demo/metrics` e respostas 422, 413 e 429 reais. Por usar uma cota compartilhada no processo, reinicie o servidor antes de repetir. **Não execute esse script contra uma implantação pública.**

As 20 amostras por rota são sequenciais, com conexão nova em cada chamada; p95 usa o método de posto mais próximo. O `VmHWM` local, quando disponível, é o pico RSS do processo Linux. O pico do cgroup, quando disponível no runner, inclui o contêiner; a amostra de `docker stats` não é pico. Nenhuma dessas medições prevê latência, disponibilidade ou capacidade no Render.

## Antes de publicar (com autorização)

1. Validar o YAML e conferir no workspace correto a origem, a branch e o commit. A prévia deve listar só um serviço web Free, sem extras pagos. Conferir franquias e política de cobrança do workspace; se o serviço já existir, não criar duplicata. Confirmar também o direito de hospedar o modelo treinado e usar os materiais de terceiros: a licença MIT do código [não os abrange](../LICENSE-SCOPE.md).
2. Confirmar `PORT=8000` e bind em `0.0.0.0:8000`, Dockerfile padrão, health check em `/health`, um worker e variáveis do Blueprint. O Dockerfile usa porta fixa; se a configuração da porta mudar, alinhar ambos.
3. Com o serviço criado separadamente, testar em janela anônima: HTTPS, raiz, `/health` com modelo carregado, demo, perfis A/B/C, lote, mudança de limiar sem alterar probabilidades, viewport móvel e retomada depois de inatividade. Não enviar dados pessoais ou tentar saturar o serviço. Se falhar, não divulgar o link.
4. Confirmar a branch configurada antes de trocar ou excluir a branch de trabalho. Não ativar deploy automático sem decisão explícita.

O Render Free oferece 0,1 CPU, 512 MB e franquia mensal de 750 horas por workspace; após 15 minutos sem tráfego, o próximo acesso pode esperar cerca de um minuto. Tráfego e minutos de build têm franquias próprias. O sistema de arquivos é efêmero. A quota da demo é global por processo, não por visitante; não é garantia de disponibilidade nem controle de acesso. Este projeto não é serviço de produção.

Referências oficiais: [Blueprint](https://render.com/docs/blueprint-spec) · [serviços e portas](https://render.com/docs/web-services) · [plano Free](https://render.com/docs/free).
