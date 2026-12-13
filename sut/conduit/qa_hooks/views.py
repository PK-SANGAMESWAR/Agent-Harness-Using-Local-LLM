from django.http import HttpRequest, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from .seed import reset_demo


@require_GET
def health(request: HttpRequest) -> JsonResponse:
    return JsonResponse({"status": "ok"})


@csrf_exempt
@require_POST
def sut_reset(request: HttpRequest) -> JsonResponse:
    reset_demo()
    return JsonResponse({"status": "reset"})
