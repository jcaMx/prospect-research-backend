import http
import os
from pathlib import Path

from flask import Blueprint, Response, jsonify, request, send_from_directory
from pydantic import ValidationError

from .schemas import ProspectRequest, ProspectResponse, SlidesRequest
from ..services.prospect_service import run_prospect_with_output
from ..services.slide_service import (
    SlideServiceError,
    build_audio_download_path,
    build_slides_payload,
    download_audio_zip,
    get_slide_status,
    start_slide_generation,
)

BACKEND_URL=os.getenv("BACKEND_URL", "http://localhost:5000")
    
api_bp = Blueprint("api", __name__)
OUTPUT_DIR = Path(__file__).resolve().parents[1] / "core" / "output"


@api_bp.get("/health")
def health():
    return {"ok": True}

@api_bp.post("/prospect")
def prospect():
    try:
        payload = ProspectRequest.model_validate(request.get_json(force=True))
    except ValidationError as exc:
        return jsonify({"error": "invalid_request", "details": exc.errors()}), 400

    result, output_files = run_prospect_with_output(payload)
    if output_files:
        base_url = BACKEND_URL
        output_files = {
            "json_path": f"{base_url}/output/{Path(output_files['json_path']).name}",
            "md_path": f"{base_url}/output/{Path(output_files['md_path']).name}",
        }

    response = ProspectResponse(result=result.model_dump(), output_files=output_files)
    return jsonify(response.model_dump())


@api_bp.post("/prospect/slides")
def prospect_slides():
    try:
        payload = SlidesRequest.model_validate(request.get_json(force=True))
    except ValidationError as exc:
        return jsonify({"error": "invalid_request", "details": exc.errors()}), 400

    try:
        result = payload.result
        if not result:
            prospect_payload = payload.to_prospect_request()
            pipeline_result, _ = run_prospect_with_output(prospect_payload)
            result = pipeline_result.model_dump()

        slides_payload = build_slides_payload(payload.to_prospect_request(), result)
        response = start_slide_generation(slides_payload)
        return jsonify(response), http.HTTPStatus.ACCEPTED
    except SlideServiceError as exc:
        return jsonify({"error": exc.message}), exc.status_code


@api_bp.get("/prospect/slides/<request_id>")
def prospect_slides_status(request_id: str):
    try:
        response = get_slide_status(request_id)
        if response.get("audio_download_url"):
            response["audio_download_url"] = build_audio_download_path(request_id)
        return jsonify(response)
    except SlideServiceError as exc:
        return jsonify({"error": exc.message, "status": "error"}), exc.status_code


@api_bp.get("/prospect/slides/<request_id>/audio.zip")
def prospect_slides_audio_zip(request_id: str):
    try:
        body, filename, content_type = download_audio_zip(request_id)
        return Response(
            body,
            mimetype=content_type,
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    except SlideServiceError as exc:
        return jsonify({"error": exc.message, "status": "error"}), exc.status_code


@api_bp.get("/output/<path:filename>")
def download_output(filename: str):
    return send_from_directory(OUTPUT_DIR, filename, as_attachment=True)
