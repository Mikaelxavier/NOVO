
# Controle Uber - Versão Completa

Este pacote contém um app Streamlit para controle de ganhos, gastos e metas, pronto para usar com Supabase.

## Arquivos
- `app.py` - aplicativo Streamlit principal
- `requirements.txt` - dependências
- `logo.png` / `icon.png` - logo e ícone (placeholders)
- `README.md` - este arquivo

## SQL para criar as tabelas no Supabase
No painel do Supabase, abra **SQL Editor** e rode o seguinte SQL:

```
create extension if not exists "pgcrypto";

create table if not exists transactions (
  id uuid primary key default gen_random_uuid(),
  user_id text,
  tipo text,
  valor numeric,
  descricao text,
  data date,
  created_at timestamptz default now()
);

create table if not exists metas (
  id uuid primary key default gen_random_uuid(),
  user_id text,
  daily numeric,
  weekly numeric,
  monthly numeric,
  updated_at timestamptz default now()
);
```

## Passo a passo para publicar (resumido)
1. Crie um repositório no GitHub e envie os arquivos deste pacote.  
2. No Streamlit Cloud (https://share.streamlit.io) conecte sua conta GitHub e faça **New app** apontando para `app.py`.  
3. Em Streamlit Cloud, abra **Settings → Secrets** e cole:
```
SUPABASE_URL="https://SEU_PROJECT.supabase.co"
SUPABASE_KEY="SUA_CHAVE_ANON"
```
4. No Supabase, para testes, desative Row Level Security (RLS) nas tabelas ou crie políticas adequadas.  
5. Clique em **Deploy** no Streamlit Cloud.  
6. Abra o link no Safari (iPhone) ou Chrome (Android) e escolha **Adicionar à Tela de Início**.

## Observações
- Por segurança este pacote **não** embute suas chaves. Coloque-as no Streamlit Secrets.  
- Se preferir, posso enviar instruções para testar localmente (com `.streamlit/secrets.toml`).
