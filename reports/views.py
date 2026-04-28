import base64
from django.shortcuts import render, redirect
from django.views import View
from myRequest.views import UserObjectMixins
import aiohttp
import asyncio
from django.contrib import messages
from asgiref.sync import sync_to_async
import logging
from django.core.cache import cache
from django.http import HttpResponse, JsonResponse
import io as BytesIO


# Create your views here.
class LeaveReport(UserObjectMixins, View):
    async def get(self, request):
        try:
            full_name = await sync_to_async(request.session.__getitem__)("full_name")
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")
            UserId = await sync_to_async(request.session.__getitem__)("User_ID")

            async with aiohttp.ClientSession() as session:
                task = asyncio.ensure_future(
                    self.fetch_one_filtered_data(
                        session, "/QyLeaveApplications", "User_ID", "eq", UserId
                    )
                )
                response = await asyncio.gather(task)

                approvedLeave = [
                    x for x in response[0]["data"] if x["Status"] == "Released"
                ]
            ctx = {
                "full": full_name,
                "encoded_string": encoded_string,
                "image_format": image_format,
                "approvedLeave": approvedLeave,
            }
        except Exception as e:
            logging.exception(e)
            return redirect("dashboard")
        return render(request, "leave_report.html", ctx)

    async def post(self, request):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)(
                "soap_headers"
            )
            employeeNo = await sync_to_async(request.session.__getitem__)(
                "Employee_No_"
            )
            document_type = int(request.POST.get("document_type"))
            documentID = request.POST.get("documentID")

            if document_type == 1:
                filenameFromApp = f"Leave_Statement_{documentID}.pdf"

                response = self.make_soap_request(
                    soap_headers,
                    "FnGenerateLeaveStatement",
                    employeeNo,
                    filenameFromApp,
                    "",
                )

            elif document_type == 2:
                filenameFromApp = f"Leave_Report_{documentID}.pdf"

                response = self.make_soap_request(
                    soap_headers,
                    "FnGenerateLeaveReport",
                    employeeNo,
                    filenameFromApp,
                    documentID,
                )

            buffer = BytesIO.BytesIO()
            content = base64.b64decode(response)
            buffer.write(content)
            buffer.seek(0)

            pdf_data = buffer.getvalue()

            return JsonResponse(
                {
                    "pdf": base64.b64encode(pdf_data).decode("utf-8"),
                    "filename": filenameFromApp,
                }
            )

        except Exception as e:
            messages.error(request, f"{e}")
            print(e)
            return redirect("LeaveReport")
