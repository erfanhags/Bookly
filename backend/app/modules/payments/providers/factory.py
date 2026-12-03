from app.modules.payments.providers.zibal import ZibalGateway


def get_payment_gateway():
    return ZibalGateway()
