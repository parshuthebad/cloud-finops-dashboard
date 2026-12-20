import json
from app.adapters.aws_adapter import AWSCloudAdapter
from app.adapters.azure_adapter import AzureCloudAdapter
from app.adapters.base_adapter import BaseCloudAdapter
from app.adapters.mock_cloud_adapter import MockCloudAdapter
from app.core.config import settings
from app.core.security import decrypt_credentials
from app.models import CloudAccount, CloudProvider


def get_cloud_adapter(account: CloudAccount) -> BaseCloudAdapter:
    if settings.SIMULATOR_MODE or account.is_simulator or not account.encrypted_credentials:
        return MockCloudAdapter(account.provider, account.external_account_id)

    creds = json.loads(decrypt_credentials(account.encrypted_credentials))
    if account.provider == CloudProvider.AWS:
        return AWSCloudAdapter(account.provider, account.external_account_id, creds)
    return AzureCloudAdapter(account.provider, account.external_account_id, creds)
