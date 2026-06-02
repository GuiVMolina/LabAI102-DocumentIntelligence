import os
from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from azure.core.credentials import AzureKeyCredential
from azure.ai.formrecognizer import DocumentAnalysisClient
from dotenv import load_dotenv
import uvicorn

load_dotenv()

app = FastAPI(title="Auditoria de Recibos API")

# Libera o CORS para evitar bloqueios no navegador
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Monta a pasta de arquivos estáticos (CSS/JS)
app.mount("/static", StaticFiles(directory="static"), name="static")

ENDPOINT = os.getenv("DOC_INTELLI_ENDPOINT")
KEY = os.getenv("DOC_INTELLI_KEY")

cliente_documentos = DocumentAnalysisClient(
    endpoint=ENDPOINT, credential=AzureKeyCredential(KEY)
)


@app.get("/")
async def pagina_inicial():
    # Entrega o HTML direto da pasta 'template' (no singular, igual ao seu exemplo)
    return FileResponse("template/index.html")


@app.post("/analisar")
async def analisar_recibo(arquivo: UploadFile = File(...)):
    try:
        conteudo_arquivo = await arquivo.read()

        operacao = cliente_documentos.begin_analyze_document(
            model_id="prebuilt-receipt", document=conteudo_arquivo
        )
        recibos_extraidos = operacao.result()

        dados_recibo = {}

        for documento in recibos_extraidos.documents:
            nome_loja = documento.fields.get("MerchantName")
            total_gasto = documento.fields.get("Total")
            data_compra = documento.fields.get("TransactionDate")

            dados_recibo = {
                "fornecedor": nome_loja.value if nome_loja else "Não identificado",
                "data": str(data_compra.value) if data_compra else "Não identificada",
                "total": (
                    f"R${total_gasto.value:.2f}" if total_gasto else "Não identificado"
                ),
            }
            break  # Pega apenas o primeiro recibo detectado

        return {"sucesso": True, "dados": dados_recibo}

    except Exception as erro:
        return {"sucesso": False, "erro": str(erro)}


if __name__ == "__main__":
    # Inicialização limpa passando o objeto app diretamente, igual ao seu exemplo
    uvicorn.run(app, host="127.0.0.1", port=8000)
