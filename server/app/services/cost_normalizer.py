from app.models import CloudProvider, ServiceCategory

AWS_SERVICE_MAP: dict[str, ServiceCategory] = {
    "ec2": ServiceCategory.COMPUTE,
    "lambda": ServiceCategory.COMPUTE,
    "s3": ServiceCategory.STORAGE,
    "ebs": ServiceCategory.STORAGE,
    "rds": ServiceCategory.DATABASE,
    "dynamodb": ServiceCategory.DATABASE,
    "eks": ServiceCategory.CONTAINERS,
    "ecs": ServiceCategory.CONTAINERS,
    "vpc": ServiceCategory.NETWORKING,
    "data transfer": ServiceCategory.NETWORKING,
    "cloudfront": ServiceCategory.NETWORKING,
}

AZURE_SERVICE_MAP: dict[str, ServiceCategory] = {
    "virtual machines": ServiceCategory.COMPUTE,
    "app service": ServiceCategory.COMPUTE,
    "blob storage": ServiceCategory.STORAGE,
    "storage": ServiceCategory.STORAGE,
    "managed disks": ServiceCategory.STORAGE,
    "azure sql": ServiceCategory.DATABASE,
    "cosmos db": ServiceCategory.DATABASE,
    "kubernetes": ServiceCategory.CONTAINERS,
    "container": ServiceCategory.CONTAINERS,
    "virtual network": ServiceCategory.NETWORKING,
    "bandwidth": ServiceCategory.NETWORKING,
}


def normalize_service_category(provider: CloudProvider, raw_service_name: str) -> ServiceCategory:
    cleaned = raw_service_name.strip().lower()
    mapping = AWS_SERVICE_MAP if provider == CloudProvider.AWS else AZURE_SERVICE_MAP

    for keyword, category in mapping.items():
        if keyword in cleaned:
            return category
    return ServiceCategory.OTHER
