from src.models import Alert, StoredFile


def build_alert(file_item: StoredFile) -> Alert:
    if file_item.processing_status == "failed":
        return Alert(file_id=file_item.id, level="critical", message="File processing failed")

    if file_item.requires_attention:
        return Alert(
            file_id=file_item.id,
            level="warning",
            message=f"File requires attention: {file_item.scan_details}",
        )

    return Alert(file_id=file_item.id, level="info", message="File processed successfully")
