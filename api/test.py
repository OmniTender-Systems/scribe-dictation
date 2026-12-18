def handler(request):
    return {
        'statusCode': 200,
        'headers': {'Content-Type': 'application/json'},
        'body': '{"message": "Python API works!", "method": "%s"}' % request.get('method', 'GET')
    }