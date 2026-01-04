import aws_cdk as core
import aws_cdk.assertions as assertions

from cdk_image_resize.cdk_image_resize_stack import CdkImageResizeStack

# example tests. To run these tests, uncomment this file along with the example
# resource in cdk_image_resize/cdk_image_resize_stack.py
def test_sqs_queue_created():
    app = core.App()
    stack = CdkImageResizeStack(app, "cdk-image-resize")
    template = assertions.Template.from_stack(stack)

#     template.has_resource_properties("AWS::SQS::Queue", {
#         "VisibilityTimeout": 300
#     })
