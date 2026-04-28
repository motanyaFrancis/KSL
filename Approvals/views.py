import asyncio
import json
import logging
import aiohttp
from django.shortcuts import render, redirect
import requests
from django.conf import settings as config
import datetime as dt
from django.contrib import messages
import base64
from django.http import HttpResponse
from django.views import View
from django.core.cache import cache
from myRequest.views import UserObjectMixins
from asgiref.sync import sync_to_async
from datetime import datetime
from django.core.serializers.json import DjangoJSONEncoder


# Create your views here.
class UserObjectMixin(object):
    model = None
    session = requests.Session()
    session.auth = config.AUTHS
    todays_date = dt.datetime.now().strftime("%b. %d, %Y %A")

    def get_object(self, endpoint):
        response = self.session.get(endpoint, timeout=10).json()
        return response


class Approve(UserObjectMixins, View):
    async def get(self, request):
        try:
            ctx = {}
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")
            User_ID = await sync_to_async(request.session.__getitem__)("User_ID")
            full_name = await sync_to_async(request.session.__getitem__)("full_name")
            Document_Types = [
                "19",
                "20",
                "21",
                "7",
                "13",
                "8",
                "12",
                "53",
                "11",
                "6",
                "9",
                "10",
                "55",
                "Invoice",
                "29",
                "23",
                "31",
                "30",
            ]
            async with aiohttp.ClientSession() as session:
                task_open_approvals = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyApprovalEntries", "Approver_ID", "eq", User_ID
                    )
                )
                response = await asyncio.gather(task_open_approvals)

                open_approvals = [
                    x
                    for x in response[0]
                    if x["Status"] == "Open" and x["Document_Type"] in Document_Types
                ]
                closed_approvals = [
                    x
                    for x in response[0]
                    if x["Status"] == "Approved"
                    and x["Document_Type"] in Document_Types
                ]
                rejected_approvals = [
                    x
                    for x in response[0]
                    if x["Status"] == "Rejected"
                    and x["Document_Type"] in Document_Types
                ]
                ctx = {
                    "open_approvals": open_approvals,
                    "encoded_string": encoded_string,
                    "image_format": image_format,
                    "closed_approvals": closed_approvals,
                    "rejected_approvals": rejected_approvals,
                    "full": full_name,
                }
        except Exception as e:
            logging.exception(e)
            messages.error(request, f"{e}")
            return redirect("dashboard")
        return render(request, "Approve.html", ctx)


class ApproveDetails(UserObjectMixins, View):
    async def get(self, request, pk):
        try:
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")
            dpt = await sync_to_async(request.session.__getitem__)(
                "User_Responsibility_Center"
            )
            full_name = await sync_to_async(request.session.__getitem__)("full_name")
            HOD_User = await sync_to_async(request.session.__getitem__)("HOD_User")
            Employee_No_ = await sync_to_async(request.session.__getitem__)(
                "Employee_No_"
            )
            User_ID = await sync_to_async(request.session.__getitem__)("User_ID")
            if "&" in dpt:
                dpt = dpt.replace("&", "%26")

            data = []
            allFiles = []
            ImprestLine = []
            TrainLine = []
            SurrenderLines = []
            ClaimLines = []
            PurchaseLines = []
            RepairLines = []
            StoreLines = []
            VoucherLines = []
            PettyLines = []
            PettySurrenderLines = []
            state = None
            res = {}
            leave_applicant = None

            async with aiohttp.ClientSession() as session:
                task_open_approvals = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyApprovalEntries", "Document_No_", "eq", pk
                    )
                )
                task_get_attachments = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyDocumentAttachments", "No_", "eq", pk
                    )
                )
                task_get_imprests = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyImprests", "No_", "eq", pk
                    )
                )

                task_get_imprest_lines = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyImprestLines", "AuxiliaryIndex1", "eq", pk
                    )
                )
                task_get_leave = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyLeaveApplications", "Application_No", "eq", pk
                    )
                )
                task_get_training = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyTrainingRequests", "Request_No_", "eq", pk
                    )
                )
                task_get_training_lines = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session,
                        "/QyTrainingNeedsRequest",
                        "Source_Document_No",
                        "eq",
                        pk,
                    )
                )
                task_get_surrender = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyImprestSurrenders", "No_", "eq", pk
                    )
                )
                task_get_surrender_lines = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyImprestSurrenderLines", "No", "eq", pk
                    )
                )
                task_get_claims = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyStaffClaims", "No_", "eq", pk
                    )
                )
                task_get_claim_lines = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyStaffClaimLines", "No", "eq", pk
                    )
                )
                task_get_purchases = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyPurchaseRequisitionHeaders", "No_", "eq", pk
                    )
                )
                task_get_purchase_lines = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session,
                        "/QyPurchaseRequisitionLines",
                        "AuxiliaryIndex1",
                        "eq",
                        pk,
                    )
                )
                task_get_repair = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyRepairRequisitionHeaders", "No_", "eq", pk
                    )
                )
                task_get_repair_lines = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session,
                        "/QyRepairRequisitionLines",
                        "AuxiliaryIndex1",
                        "eq",
                        pk,
                    )
                )
                task_get_store = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyStoreRequisitionHeaders", "No_", "eq", pk
                    )
                )
                task_get_store_lines = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyStoreRequisitionLines", "AuxiliaryIndex1", "eq", pk
                    )
                )
                task_get_voucher = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyPaymentVoucherHeaders", "No_", "eq", pk
                    )
                )
                task_get_voucher_lines = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyPaymentVoucherLines", "No", "eq", pk
                    )
                )
                task_get_petty_cash = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyPettyCashHeaders", "No_", "eq", pk
                    )
                )
                task_get_petty_cash_lines = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyPettyCashLines", "No", "eq", pk
                    )
                )

                task_get_petty_surrender = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyPettyCashSurrenderHeaders", "No_", "eq", pk
                    )
                )
                task_get_petty_surrender_lines = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyPettyCashSurrenderLines", "No", "eq", pk
                    )
                )
                task_get_advance = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QySalaryAdvances", "Loan_No", "eq", pk
                    )
                )
                task_get_transfer = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyEmployeeTransfers", "TransferNo", "eq", pk
                    )
                )
                task_get_promotions = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyEmployeePromotions", "No", "eq", pk
                    )
                )
                task_get_acting = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyEmployeeActingPositions", "No", "eq", pk
                    )
                )
                task_get_ProcurementMethod = asyncio.ensure_future(
                    self.simple_fetch_data(session, "/QyProcurementMethodSetups")
                )
                task_get_relievers = asyncio.ensure_future(
                    self.simple_fetch_data(session, "/QyEmployees")
                )
                task_get_transport = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyTransportRequisitions", "Request_No_", "eq", pk
                    )
                )
                task_get_traveling = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session,
                        "/QyTransportRequisitionEmployees",
                        "Request_No_",
                        "eq",
                        pk,
                    )
                )
                task_get_delegates = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session,
                        "/QyUserSetup",
                        "Employee_No_",
                        "ne",
                        Employee_No_,
                    )
                )

                response = await asyncio.gather(
                    task_open_approvals,
                    task_get_attachments,
                    task_get_imprests,
                    task_get_imprest_lines,
                    task_get_leave,
                    task_get_training,
                    task_get_training_lines,
                    task_get_surrender,
                    task_get_surrender_lines,
                    task_get_claims,
                    task_get_claim_lines,
                    task_get_purchases,
                    task_get_purchase_lines,
                    task_get_repair,
                    task_get_repair_lines,
                    task_get_store,
                    task_get_store_lines,
                    task_get_voucher,
                    task_get_voucher_lines,
                    task_get_petty_cash,
                    task_get_petty_cash_lines,
                    task_get_petty_surrender,
                    task_get_petty_surrender_lines,
                    task_get_advance,
                    task_get_transfer,
                    task_get_promotions,
                    task_get_acting,
                    task_get_ProcurementMethod,
                    task_get_relievers,
                    task_get_transport,
                    task_get_traveling,
                    task_get_delegates,
                )

                for document in response[0]:
                    if document["Approver_ID"] == User_ID:
                        res = document
                    allFiles = [x for x in response[1]]

                    for imprest in response[2]:
                        data = imprest
                        state = "Imprest"

                    ImprestLine = [x for x in response[3] if x["AuxiliaryIndex1"] == pk]
                    for leave in response[4]:
                        data = leave
                        state = "Leave"
                        leave_applicant = leave["Employee_No"]

                    for train in response[5]:
                        data = train
                        state = "Training"
                    TrainLine = [
                        x for x in response[6] if x["Source_Document_No"] == pk
                    ]
                    for surrender in response[7]:
                        data = surrender
                        state = "Surrender"

                    SurrenderLines = [x for x in response[8] if x["No"] == pk]
                    for claim in response[9]:
                        data = claim
                        state = "Staff Claim"
                    ClaimLines = [x for x in response[10] if x["No"] == pk]
                    for purchase in response[11]:
                        data = purchase
                        state = "Purchase"
                    PurchaseLines = [
                        x for x in response[12] if x["AuxiliaryIndex1"] == pk
                    ]
                    for repair in response[13]:
                        data = repair
                        state = "Repair"

                    RepairLines = [
                        x for x in response[14] if x["AuxiliaryIndex1"] == pk
                    ]
                    for store in response[15]:
                        data = store
                        state = "Store"

                    StoreLines = [x for x in response[16] if x["AuxiliaryIndex1"] == pk]
                    for voucher in response[17]:
                        data = voucher
                        state = "voucher"

                    VoucherLines = [x for x in response[18] if x["No"] == pk]
                    for petty in response[19]:
                        data = petty
                        state = "petty cash"
                    PettyLines = [x for x in response[20] if x["No"] == pk]
                    for pettySurrender in response[21]:
                        data = pettySurrender
                        state = "petty cash surrender"

                    PettySurrenderLines = [x for x in response[22] if x["No"] == pk]

                    for advance in response[23]:
                        data = advance
                        state = "advance"
                    for transfer in response[24]:
                        data = transfer
                        state = "Transfer"
                    for promotion in response[25]:
                        data = promotion
                        state = "Promotion"
                    for acting in response[26]:
                        data = acting
                        state = "Acting"

                    ProcurementMethods = [x for x in response[27]]
                    relievers = [
                        x
                        for x in response[28]
                        if x["Global_Dimension_2_Code"] == dpt[0]
                        and x["No_"] != leave_applicant
                    ]

                    for transport in response[29]:
                        data = transport
                        state = "Transport"
                    travel = [x for x in response[30] if x["Request_No_"] == pk]
                    delegates = [
                        x
                        for x in response[31]
                        if x["HOD_User"] == True
                        and x["Employee_No_"] != leave_applicant
                    ]
                ctx = {
                    "res": res,
                    "file": allFiles,
                    "data": data,
                    "state": state,
                    "ImpLine": ImprestLine,
                    "TrainLine": TrainLine,
                    "SurrenderLines": SurrenderLines,
                    "ClaimLines": ClaimLines,
                    "PurchaseLines": PurchaseLines,
                    "RepairLines": RepairLines,
                    "StoreLines": StoreLines,
                    "VoucherLines": VoucherLines,
                    "PettyLines": PettyLines,
                    "PettySurrenderLines": PettySurrenderLines,
                    "full": full_name,
                    "encoded_string": encoded_string,
                    "image_format": image_format,
                    "ProcurementMethods": ProcurementMethods,
                    "relievers": relievers,
                    "HOD_User": HOD_User,
                    "travel": travel,
                    "delegates": delegates,
                }
        except Exception as e:
            messages.error(request, f"{e}")
            return redirect("dashboard")

        return render(request, "approveDetails.html", ctx)


class ApprovalAction(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            soap_headers = request.session["soap_headers"]
            entryNo = int(request.POST.get("entryNo"))
            myUserID = request.session["User_ID"]
            myAction = request.POST.get("myAction")
            approvalComments = request.POST.get("approvalComments")
            documentNo = pk
            procurement_method = request.POST.get("procurement_method")
            method_justification = request.POST.get("method_justification")
            reliever = request.POST.get("reliever")
            newAppliedDays = int(request.POST.get("newAppliedDays"))
            Start_Date = datetime.strptime(
                request.POST.get("Start_Date"), "%Y-%m-%d"
            ).date()
            Start_Date_str = Start_Date.strftime("%Y-%m-%d")
            delegate = request.POST.get("delegate")

            if not reliever or reliever == "":
                reliever = ""

            procurement = {
                "procurementMethod": procurement_method,
                "procurementMethodJustification": method_justification,
                "relieverNo": reliever,
                "newAppliedDays": newAppliedDays,
                "newStartDate": Start_Date_str,
                "delegateTo": delegate,
            }

            procurement_string = json.dumps(procurement, cls=DjangoJSONEncoder)

            response = self.make_soap_request(
                soap_headers,
                "FnDocumentApproval",
                entryNo,
                documentNo,
                myUserID,
                approvalComments,
                myAction,
                procurement_string,
            )

            print("response:", response)
            if response == True:
                messages.success(request, "Request successful")
                return redirect("approve")
            messages.error(request, f"{response}")
            return redirect("ApproveData", pk=pk)
        except Exception as e:
            logging.exception(e)
            messages.info(request, e)
            return redirect("ApproveData", pk=pk)


def viewDocs(request, pk, id):
    if request.method == "POST":
        docNo = pk
        attachmentID = int(request.POST.get("attachmentID"))
        File_Name = request.POST.get("File_Name")
        File_Extension = request.POST.get("File_Extension")
        tableID = int(id)

        try:
            response = config.CLIENT.service.FnGetDocumentAttachment(
                docNo, attachmentID, tableID
            )
            file_name = File_Name.split()
            filenameFromApp = file_name[0] + "." + File_Extension
            content = base64.b64decode(response)

            # Set the correct content type for PDF files
            content_type = "application/pdf"

            # Use HttpResponse with the 'inline' disposition type
            response = HttpResponse(content, content_type=content_type)
            response["Content-Disposition"] = f'inline; filename="{filenameFromApp}"'
            return response
        except Exception as e:
            messages.info(request, e)
            return redirect("auth")
    return redirect("auth")


class PurchaseApproval(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            procurement_method = request.POST.get("procurement_method")
            soap_headers = request.session["soap_headers"]

            response = self.make_soap_request(
                soap_headers, "FunctionName", pk, procurement_method
            )

            if response == True:
                messages.success(request, "Request successful")
                return redirect("approve")
            messages.error(request, f"{response}")
            return redirect("ApproveData", pk=pk)
        except Exception as e:
            logging.exception(e)
            messages.info(request, e)
            return redirect("ApproveData", pk=pk)
