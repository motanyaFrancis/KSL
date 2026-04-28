from django.shortcuts import render, redirect
from django.views import View
import logging
from django.contrib import messages
import aiohttp
import asyncio
from asgiref.sync import sync_to_async
from myRequest.views import UserObjectMixins
from django.core.cache import cache
from datetime import datetime

# Create your views here.


class Transfers(View, UserObjectMixins):
    async def get(self, request):
        try:
            empNo = await sync_to_async(request.session.__getitem__)("Employee_No_")
            full_Name = await sync_to_async(request.session.__getitem__)("full_name")
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")
            ctx = {}
            async with aiohttp.ClientSession() as session:
                task_get_advances = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyEmployeeTransfers", "EmployeeNo", "eq", empNo
                    )
                )
                task_get_regions = asyncio.ensure_future(
                    self.simple_fetch_data(session, "/QyDimensionValues")
                )
                response = await asyncio.gather(task_get_advances, task_get_regions)
                new_transfers = [x for x in response[0] if x["Status"] == "New"]
                pending_transfers = [
                    x for x in response[0] if x["Status"] == "Pending Approval"
                ]
                released = [x for x in response[0] if x["Status"] == "Released"]
                region = [
                    x
                    for x in response[1]
                    if x["Global_Dimension_No_"] == 1 and x["Blocked"] == False
                ]
                division = [
                    x
                    for x in response[1]
                    if x["Global_Dimension_No_"] == 2 and x["Blocked"] == False
                ]
                ctx = {
                    "new_transfers": new_transfers,
                    "pending_transfers": pending_transfers,
                    "released": released,
                    "full": full_Name,
                    "region": region,
                    "division": division,
                    "encoded_string": encoded_string,
                    "image_format": image_format,
                }
        except Exception as e:
            logging.exception(e)
            return redirect("dashboard")

        return render(request, "transfers.html", ctx)

    async def post(self, request):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)(
                "soap_headers"
            )
            TransferNo = request.POST.get("TransferNo")
            empNo = await sync_to_async(request.session.__getitem__)("Employee_No_")
            transferType = int(request.POST.get("transferType"))
            transferReason = request.POST.get("transferReason")
            requestedBy = int(request.POST.get("requestedBy"))
            region = request.POST.get("region")
            division = request.POST.get("division")
            User_ID = await sync_to_async(request.session.__getitem__)("User_ID")
            myAction = request.POST.get("myAction")
            transferDate = datetime.strptime(
                request.POST.get("transferDate"), "%Y-%m-%d"
            ).date()

            if transferType == 1 or region == "":
                region = await sync_to_async(request.session.__getitem__)("Region")

            response = self.make_soap_request(
                soap_headers,
                "FnEmployeeTransferRequest",
                TransferNo,
                empNo,
                transferType,
                region,
                division,
                transferReason,
                requestedBy,
                User_ID,
                myAction,
                transferDate,
            )
            if response != "" and response != None and response != "0":
                messages.success(request, "Saved successfully")
                return redirect("transferDetails", pk=response)
            messages.error(request, f"{response}")
            return redirect("transfer")

        except Exception as e:
            logging.exception(e)
            messages.error(request, f"{e}")
            return redirect("transfer")


class TransferDetails(View, UserObjectMixins):
    async def get(self, request, pk):
        try:
            ctx = {}
            full_Name = await sync_to_async(request.session.__getitem__)("full_name")
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")
            async with aiohttp.ClientSession() as session:
                task_get_advances = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyEmployeeTransfers", "TransferNo", "eq", pk
                    )
                )
                task_get_approvers = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyApprovalEntries", "Document_No_", "eq", pk
                    )
                )

                response = await asyncio.gather(task_get_advances, task_get_approvers)
                Approvers = [x for x in response[1]]
                ctx = {
                    "res": response[0][0],
                    "full": full_Name,
                    "Approvers": Approvers,
                    "encoded_string": encoded_string,
                    "image_format": image_format,
                }

        except Exception as e:
            logging.exception(e)
            return redirect("dashboard")
        return render(request, "transferDetails.html", ctx)


class SubmitTransfer(UserObjectMixins, View):
    async def post(self, request):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)(
                "soap_headers"
            )
            empNo = request.session.__getitem__("Employee_No_")
            transferNo = request.POST.get("TransferNo")
            myAction = request.POST.get("myAction")

            response = self.make_soap_request(
                soap_headers, "FnEmployeeTransferApproval", transferNo, empNo, myAction
            )
            if response == True:
                messages.success(request, "updated successfully")
                return redirect("transferDetails", pk=transferNo)
            messages.error(request, f"{response}")
            return redirect("transferDetails", pk=transferNo)
        except Exception as e:
            logging.exception(e)
            return redirect("transferDetails", pk=transferNo)
