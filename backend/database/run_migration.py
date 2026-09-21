import pg8000.dbapi
import ssl
import os

def load_env():
    values = {}
    env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
    if os.path.exists(env_path):
        with open(env_path, encoding='utf-8') as env_file:
            for line in env_file:
                if '=' in line and not line.lstrip().startswith('#'):
                    key, value = line.strip().split('=', 1)
                    values[key] = value
    return values

def run_migration():
    env = load_env()
    host = env.get('DB_HOST', '')
    user = env.get('DB_USER', '')
    password = env.get('DB_PASSWORD', '')
    database = env.get('DB_NAME', 'postgres')
    port = int(env.get('DB_PORT', '5432'))
    if not all((host, user, password)):
        raise RuntimeError('Configure DB_HOST, DB_USER e DB_PASSWORD em backend/.env')

    print("📡 Conectando ao banco de dados Supabase via PostgreSQL...")
    try:
        # Supabase requer SSL para conexões diretas
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE
        
        conn = pg8000.dbapi.connect(
            host=host,
            user=user,
            password=password,
            database=database,
            port=port,
            ssl_context=ssl_context
        )
        
        cursor = conn.cursor()
        print("⚡ Executando migração para adicionar coluna de preço nos fornecedores...")
        
        # Adicionar coluna preco_encontrado
        cursor.execute("ALTER TABLE public.fornecedores_mapeados ADD COLUMN IF NOT EXISTS preco_encontrado DECIMAL(10, 2);")
        
        # Commit e fechar
        conn.commit()
        cursor.close()
        conn.close()
        print("✅ Migração executada com sucesso no banco de dados em nuvem!")
        
    except Exception as e:
        print(f"❌ Erro ao executar migração: {e}")

if __name__ == "__main__":
    run_migration()
