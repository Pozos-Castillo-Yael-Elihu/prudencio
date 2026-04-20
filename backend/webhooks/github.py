import os
import hmac
import hashlib
import logging
from fastapi import APIRouter, Request, Header, HTTPException, status
from fastapi.responses import JSONResponse

logger = logging.getLogger("prudencio.webhooks.github")
router = APIRouter(prefix="/webhooks/github", tags=["webhooks"])

GITHUB_SECRET = os.environ.get("GITHUB_WEBHOOK_SECRET", "")

def verify_signature(payload: bytes, signature: str) -> bool:
    if not GITHUB_SECRET:
        logger.warning("No GITHUB_WEBHOOK_SECRET set, skipping signature verification.")
        return True
    if not signature:
        logger.error("No X-Hub-Signature-256 header provided.")
        return False
    sha_name, sig = signature.split("=", 1)
    if sha_name != "sha256":
        logger.error(f"Unsupported signature type: {sha_name}")
        return False
    mac = hmac.new(GITHUB_SECRET.encode(), msg=payload, digestmod=hashlib.sha256)
    expected = mac.hexdigest()
    if not hmac.compare_digest(expected, sig):
        logger.error("GitHub webhook signature mismatch.")
        return False
    return True

@router.post("/")
async def github_webhook(
    request: Request,
    x_github_event: str = Header(None, alias="X-GitHub-Event"),
    x_hub_signature_256: str = Header(None, alias="X-Hub-Signature-256"),
):
    try:
        payload = await request.body()
        if not verify_signature(payload, x_hub_signature_256):
            logger.warning("Invalid signature for GitHub webhook.")
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid signature")
        event = x_github_event or "unknown"
        data = await request.json()
        logger.info(f"Received GitHub event: {event}")
        # Manejo de eventos específicos
        if event == "ping":
            return JSONResponse({"msg": "pong", "hook_id": data.get("hook_id")})
        elif event == "push":
            ref = data.get("ref")
            repo = data.get("repository", {}).get("full_name")
            pusher = data.get("pusher", {}).get("name")
            logger.info(f"Push event on {repo} ({ref}) by {pusher}")
            # Aquí puedes agregar lógica para CI/CD, auto-pull, etc.
            return JSONResponse({"msg": "Push event processed", "repo": repo, "ref": ref})
        elif event == "pull_request":
            action = data.get("action")
            pr_number = data.get("number")
            repo = data.get("repository", {}).get("full_name")
            logger.info(f"Pull request #{pr_number} {action} on {repo}")
            return JSONResponse({"msg": f"Pull request {action}", "pr": pr_number})
        # Otros eventos pueden ser manejados aquí
        logger.debug(f"Unhandled GitHub event: {event}")
        return JSONResponse({"msg": f"Unhandled event: {event}"})
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Error processing GitHub webhook")
        return JSONResponse(
            status_code=500,
            content={"msg": "Internal server error", "detail": str(e)},
        )