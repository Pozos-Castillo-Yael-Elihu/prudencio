from fastapi import FastAPI, HTTPException, status, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from backend.utils.logger import get_logger
import traceback

app = FastAPI(
    title="Prudencio Interfaz API",
    description="API de control y monitoreo para el sistema Prudencio.",
    version="1.0.0"
)

logger = get_logger(__name__)

class CommandRequest(BaseModel):
    command: str = Field(..., description="Comando a ejecutar en el robot")
    parameters: dict = Field(default_factory=dict, description="Parámetros opcionales para el comando")

@app.get("/health", tags=["Sistema"])
def health_check():
    """
    Endpoint de salud para monitoreo.
    """
    return {"status": "OK", "message": "API operativa"}

@app.get("/status", tags=["Sistema"])
def get_status():
    """
    Devuelve el estado del sistema.
    """
    logger.info("Consultando estado del sistema")
    # Aquí podrías agregar más información real del sistema si está disponible
    return {
        "status": "OK",
        "message": "El sistema está funcionando correctamente"
    }

@app.post("/command", tags=["Robot"])
def send_command(request: CommandRequest):
    """
    Envía un comando al robot.
    """
    logger.info(f"Comando recibido: {request.command} | Parámetros: {request.parameters}")
    # Validación básica de comando
    if not request.command or not isinstance(request.command, str):
        logger.error("Comando inválido recibido")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="El campo 'command' es obligatorio y debe ser una cadena."
        )
    # Aquí deberías integrar con el controlador real del robot
    try:
        # Simulación de ejecución exitosa
        # resultado = robot_controller.execute_command(request.command, request.parameters)
        resultado = True  # Simulación
        if resultado:
            logger.info(f"Comando '{request.command}' ejecutado correctamente")
            return {
                "status": "success",
                "command": request.command,
                "parameters": request.parameters,
                "message": f"Comando '{request.command}' ejecutado correctamente"
            }
        else:
            logger.error(f"Fallo al ejecutar comando: {request.command}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"No se pudo ejecutar el comando '{request.command}'"
            )
    except Exception as e:
        logger.error(f"Error al ejecutar comando: {e}\n{traceback.format_exc()}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno al ejecutar el comando: {e}"
        )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Excepción global: {exc}\n{traceback.format_exc()}")
    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "message": "Error interno del servidor",
            "details": str(exc)
        }
    )