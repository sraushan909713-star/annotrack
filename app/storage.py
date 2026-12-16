# WHAT: Creates presigned S3 URLs so clients can upload files straight to S3.
# WHY:  Big videos skip our server; the API only hands out a short-lived permission.

import boto3
from flask import current_app


def create_upload_url(key, content_type):
    # boto3 reads AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY from the environment
    s3 = boto3.client("s3", region_name=current_app.config["AWS_REGION"])
    # signing happens locally, no network call to AWS here
    return s3.generate_presigned_url(
        "put_object",
        Params={
            "Bucket": current_app.config["S3_BUCKET"],
            "Key": key,
            "ContentType": content_type,
        },
        ExpiresIn=current_app.config["S3_UPLOAD_URL_EXPIRES"],
    )
