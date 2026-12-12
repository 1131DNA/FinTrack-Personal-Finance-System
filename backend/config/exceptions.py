from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is not None:
        data = response.data
        # 统一错误结构:{ message: str }
        message = data
        if isinstance(data, dict):
            message = data.get('detail') or data.get('non_field_errors') or data
        if isinstance(message, (list, tuple)):
            message = message[0] if message else ''
        response.data = {'message': message}
    return response
