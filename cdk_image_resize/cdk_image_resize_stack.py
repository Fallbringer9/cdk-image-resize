from aws_cdk import (
    Stack,
    Duration,
    aws_lambda as _lambda,
    aws_s3 as s3,
    aws_s3_notifications as s3n,
    aws_logs as logs,
)
from constructs import Construct

class CdkImageResizeStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.input_bucket = s3.Bucket(
            self,
            "InputBucket",
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            encryption=s3.BucketEncryption.S3_MANAGED,
            enforce_ssl=True,
            versioned=False
        )
        self.output_bucket = s3.Bucket(
            self,
            "OutputBucket",
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            encryption=s3.BucketEncryption.S3_MANAGED,
            enforce_ssl=True,
            versioned=False
        )

        pillow_layer = _lambda.LayerVersion(
            self,
            "PillowLayer",
            compatible_runtimes=[_lambda.Runtime.PYTHON_3_11],
            code=_lambda.Code.from_asset("layer"),
        )

        # Lambda déclenchée à chaque upload dans le bucket d'entrée
        # Elle lit l'image depuis InputBucket et écrit l'image redimensionnée dans OutputBucket
        resize_fn = _lambda.Function(
            self,
            "ImageResizeFn",
            function_name="image-resize",
            runtime=_lambda.Runtime.PYTHON_3_11,
            architecture=_lambda.Architecture.ARM_64,
            handler="handler.handler",
            code=_lambda.Code.from_asset("lambda"),
            timeout=Duration.seconds(30),
            memory_size=512,
            layers=[pillow_layer],
            environment={
                "INPUT_BUCKET": self.input_bucket.bucket_name,
                "OUTPUT_BUCKET": self.output_bucket.bucket_name,
                "OUTPUT_PREFIX": "resized/",
                "TARGET_WIDTH": "1024",
            },
            log_retention=logs.RetentionDays.ONE_WEEK,
        )

        # Principe du moindre privilège :
        # - lecture sur le bucket d'entrée
        # - écriture sur le bucket de sortie
        self.input_bucket.grant_read(resize_fn)
        self.output_bucket.grant_put(resize_fn)

        # Déclencheur S3 :
        # à chaque création d'objet dans InputBucket, la Lambda est invoquée
        self.input_bucket.add_event_notification(
            s3.EventType.OBJECT_CREATED,
            s3n.LambdaDestination(resize_fn),
        )

