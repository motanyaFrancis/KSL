import base64
import logging
from django.shortcuts import render, redirect
from datetime import datetime
import requests
from django.conf import settings as config
import datetime as dt
from django.contrib import messages
import enum
import secrets
import string
from django.http import HttpResponse, JsonResponse
import io as BytesIO
from django.views import View
from myRequest.views import UserObjectMixins
import asyncio
import aiohttp
from asgiref.sync import sync_to_async
from django.core.cache import cache


class ImprestDestinations(UserObjectMixins, View):
    async def get(self, request):
        try:
            travelType = int(request.GET.get("travelType"))
            travel = "Local"
            if travelType == 1:
                travel = "Foreign"

            response = self.one_filter(
                "/QyDestinations", "Destination_Type", "eq", travel
            )
            destination = [x for x in response[1]]
            return JsonResponse(destination, safe=False)
        except Exception as e:
            print(e)
            return JsonResponse(str(e), safe=False)


class ImprestRequisition(UserObjectMixins, View):
    def get(self, request):
        try:
            userID = request.session["User_ID"]
            full_name = request.session["full_name"]
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")
            Dpt = request.session["User_Responsibility_Center"]

            response = self.one_filter("/QyImprests", "User_Id", "eq", userID)
            openImprest = [x for x in response[1] if x["Status"] == "Open"]
            Pending = [x for x in response[1] if x["Status"] == "Pending Approval"]
            Approved = [x for x in response[1] if x["Status"] == "Released"]

            BudgetMemos = self.one_filter("/QyBudgetMemos", "CreatedBy", "eq", userID)
            memos = [x for x in BudgetMemos[1] if x["Status"] == "Approved"]

            Dimension = config.O_DATA.format("/QyDimensionValues")
            Dimension_RES = self.get_object(Dimension)
            divisions = [
                x for x in Dimension_RES["value"] if x["Global_Dimension_No_"] == 2
            ]

        except requests.exceptions.RequestException as e:
            logging.exception(e)
            messages.info(
                request, "Whoops! Something went wrong. Please Login to Continue"
            )
            return redirect("auth")
        except KeyError as e:
            logging.exception(e)
            messages.info(request, "Session Expired. Please Login")
            return redirect("auth")

        ctx = {
            "today": self.todays_date,
            "res": openImprest,
            "memos": memos,
            "response": Approved,
            "pending": Pending,
            "full": full_name,
            "encoded_string": encoded_string,
            "image_format": image_format,
            "Dpt": Dpt,
            "divisions": divisions,
        }
        return render(request, "imprestReq.html", ctx)

    def post(self, request):
        try:
            soap_headers = request.session["soap_headers"]
            imprestNo = request.POST.get("imprestNo")
            accountNo = request.session["Customer_No_"]
            responsibilityCenter = request.session["User_Responsibility_Center"][0]
            purpose = request.POST.get("purpose")
            usersId = request.session["User_ID"]
            personalNo = request.session["Employee_No_"]
            myAction = request.POST.get("myAction")
            budget_memo = request.POST.get("budget_memo")
            isOnBehalf = eval(request.POST.get("isOnBehalf"))
            divisionCode = request.POST.get("divisionCode")
            if not budget_memo or budget_memo == "":
                budget_memo = ""

            response = self.make_soap_request(
                soap_headers,
                "FnImprestHeader",
                imprestNo,
                accountNo,
                responsibilityCenter,
                purpose,
                usersId,
                personalNo,
                myAction,
                budget_memo,
                isOnBehalf,
                divisionCode,
            )

            if response != "0":
                messages.success(request, "Request Successful")
                return redirect("IMPDetails", pk=response)
            elif response == "0":
                messages.error(request, response)
                return redirect("imprestReq")
        except KeyError:
            messages.info(request, "Session Expired. Please Login")
            return redirect("auth")
        except Exception as e:
            messages.error(request, f"{e}")
            logging.exception(e)
            return redirect("imprestReq")


class ImprestDetails(UserObjectMixins, View):
    def get(self, request, pk):
        try:
            userID = request.session["User_ID"]
            res = {}
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")
            full_name = request.session["full_name"]

            response = self.double_filtered_data(
                "/QyImprests", "No_", "eq", pk, "and", "User_Id", "eq", userID
            )
            for imprest in response[1]:
                res = imprest

            Imprest_RES = self.one_filter(
                "/QyReceiptsAndPaymentTypes", "Type", "eq", "Imprest"
            )
            res_type = [x for x in Imprest_RES[1]]

            Dimension = config.O_DATA.format("/QyDimensionValues")
            Dimension_RES = self.get_object(Dimension)
            Area = [x for x in Dimension_RES["value"] if x["Global_Dimension_No_"] == 1]
            BizGroup = [
                x for x in Dimension_RES["value"] if x["Global_Dimension_No_"] == 2
            ]

            destination = config.O_DATA.format("/QyDestinations")
            res_dest = self.get_object(destination)
            Local = [x for x in res_dest["value"] if x["Destination_Type"] == "Local"]
            ForegnDest = [
                x for x in res_dest["value"] if x["Destination_Type"] == "Foreign"
            ]

            res_approver = self.one_filter(
                "/QyApprovalEntries", "Document_No_", "eq", pk
            )
            Approvers = [x for x in res_approver[1]]

            responses = self.one_filter("/QyImprestLines", "AuxiliaryIndex1", "eq", pk)
            openLines = [x for x in responses[1] if x["AuxiliaryIndex1"] == pk]

            res_file = self.one_filter("/QyDocumentAttachments", "No_", "eq", pk)
            allFiles = [x for x in res_file[1]]

            RejectedResponse = self.one_filter(
                "/QyApprovalCommentLines", "Document_No_", "eq", pk
            )
            Comments = [x for x in RejectedResponse[1]]

            QyInternalCustomers = config.O_DATA.format("/QyInternalCustomers")
            res_customer = self.get_object(QyInternalCustomers)
            accountNo = [x for x in res_customer["value"]]
        except Exception as e:
            logging.exception(e)
            messages.error(request, f"Failed, {e}")
            return redirect("imprestReq")

        ctx = {
            "today": self.todays_date,
            "res": res,
            "line": openLines,
            "Approvers": Approvers,
            "type": res_type,
            "area": Area,
            "biz": BizGroup,
            "Local": Local,
            "full": full_name,
            "Foreign": ForegnDest,
            "dest": destination,
            "file": allFiles,
            "Comments": Comments,
            "encoded_string": encoded_string,
            "image_format": image_format,
            "accountNo": accountNo,
        }
        return render(request, "imprestDetail.html", ctx)

    def post(self, request, pk):
        try:
            soap_headers = request.session["soap_headers"]
            lineNo = int(request.POST.get("lineNo"))
            imprestTypes = request.POST.get("imprestType")
            destination = request.POST.get("destination")
            travelDate = datetime.strptime(
                request.POST.get("travel"), "%Y-%m-%d"
            ).date()
            returnDate = datetime.strptime(
                request.POST.get("returnDate"), "%Y-%m-%d"
            ).date()
            requisitionType = request.POST.get("requisitionType")
            amount = request.POST.get("amount")
            myAction = request.POST.get("myAction")
            accountNo = request.POST.get("accountNo")

            if not accountNo:
                accountNo = ""

            class Data(enum.Enum):
                values = imprestTypes

            imprestType = (Data.values).value

            if not amount:
                amount = 0

            response = self.make_soap_request(
                soap_headers,
                "FnImprestLine",
                lineNo,
                pk,
                imprestType,
                destination,
                travelDate,
                returnDate,
                requisitionType,
                float(amount),
                myAction,
                accountNo,
            )

            if response == True:
                messages.success(request, "Request Successful")
                return redirect("IMPDetails", pk=pk)
            messages.error(request, f"{response}")
            return redirect("IMPDetails", pk=pk)
        except Exception as e:
            print(e)
            messages.error(request, f"Failed, {e}")
            logging.exception(e)
            return redirect("IMPDetails", pk=pk)


class FnDeleteImprestLine(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            soap_headers = request.session["soap_headers"]
            lineNo = int(request.POST.get("lineNo"))
            response = self.make_soap_request(
                soap_headers,
                "FnDeleteImprestLine",
                lineNo,
                pk,
            )
            if response == True:
                messages.success(request, "Request Successful")
                return redirect("IMPDetails", pk=pk)
            messages.error(request, f"{response}")
            return redirect("IMPDetails", pk=pk)
        except Exception as e:
            print(e)
            messages.error(request, f"Failed, {e}")
            logging.exception(e)
            return redirect("IMPDetails", pk=pk)


class UploadAttachment(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            attachments = request.FILES.getlist("attachment")
            soap_headers = request.session["soap_headers"]
            tableID = 52177430
            attachment_names = []
            response = False

            for file in attachments:
                fileName = file.name
                attachment_names.append(fileName)
                attachment = base64.b64encode(file.read())

                response = self.upload_attachment(
                    soap_headers,
                    pk,
                    fileName,
                    attachment,
                    tableID,
                    request.session["User_ID"],
                )
            if response is not None:
                if response == True:
                    messages.success(
                        request,
                        "Uploaded {} attachments successfully".format(len(attachments)),
                    )
                    return redirect("IMPDetails", pk=pk)
                messages.error(request, "Upload failed: {}".format(response))
                return redirect("IMPDetails", pk=pk)
            messages.error(request, "Upload failed: Response from server was None")
            return redirect("IMPDetails", pk=pk)
        except Exception as e:
            messages.error(request, "Upload failed: {}".format(e))
            logging.exception(e)
            return redirect("IMPDetails", pk=pk)


class FnDeleteImprestLine(UserObjectMixins, View):
    def post(self, request, pk):
        if request.method == "POST":
            try:
                lineNo = int(request.POST.get("lineNo"))

                response = self.zeep_client(request).service.FnDeleteImprestLine(
                    lineNo, pk
                )
                if response == True:
                    messages.success(request, "Deleted Successfully")
                    return redirect("IMPDetails", pk=pk)
                messages.error(request, response)
                return redirect("IMPDetails", pk=pk)
            except Exception as e:
                messages.error(request, f"Failed, {e}")
                logging.exception(e)
                return redirect("IMPDetails", pk=pk)
        return redirect("IMPDetails", pk=pk)


class FnGenerateImprestReport(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            filenameFromApp = "Imprest_" + pk + ".pdf"
            soap_headers = request.session["soap_headers"]
            response = self.make_soap_request(
                soap_headers,
                "FnGenerateImprestReport",
                request.session["Employee_No_"],
                filenameFromApp,
                pk,
            )
            buffer = BytesIO.BytesIO()
            content = base64.b64decode(response)
            buffer.write(content)
            responses = HttpResponse(
                buffer.getvalue(),
                content_type="application/pdf",
            )
            responses["Content-Disposition"] = f"inline;filename={filenameFromApp}"
            return responses
        except Exception as e:
            messages.error(request, f"Failed, {e}")
            logging.exception(e)
            return redirect("auth")


class DeleteImprestAttachment(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            docID = int(request.POST.get("docID"))
            tableID = int(request.POST.get("tableID"))
            soap_headers = request.session["soap_headers"]
            response = self.make_soap_request(
                soap_headers, "FnDeleteDocumentAttachment", pk, docID, tableID
            )
            if response == True:
                messages.success(request, "Deleted Successfully")
                return redirect("IMPDetails", pk=pk)
            messages.error(request, response)
            return redirect("IMPDetails", pk=pk)
        except Exception as e:
            messages.error(request, f"Failed, {e}")
            logging.exception(e)
            return redirect("IMPDetails", pk=pk)


class FnRequestPaymentApproval(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            requisitionNo = request.POST.get("requisitionNo")
            soap_headers = request.session["soap_headers"]
            response = self.make_soap_request(
                soap_headers,
                "FnRequestPaymentApproval",
                request.session["Employee_No_"],
                requisitionNo,
            )
            if response == True:
                messages.success(request, "Approval Request Sent Successfully")
                return redirect("IMPDetails", pk=pk)
            messages.success(request, response)
            return redirect("IMPDetails", pk=pk)
        except Exception as e:
            messages.error(request, f"Failed, {e}")
            logging.exception(e)
            return redirect("IMPDetails", pk=pk)


class FnCancelPaymentApproval(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            requisitionNo = request.POST.get("requisitionNo")
            soap_headers = request.session["soap_headers"]

            response = self.make_soap_request(
                soap_headers,
                "FnCancelPaymentApproval",
                request.session["Employee_No_"],
                requisitionNo,
            )
            if response == True:
                messages.success(request, "Cancel Approval Successful")
                return redirect("IMPDetails", pk=pk)
            messages.success(request, response)
            return redirect("IMPDetails", pk=pk)
        except Exception as e:
            messages.error(request, f"Failed, {e}")
            logging.exception(e)
            return redirect("IMPDetails", pk=pk)


class ImprestSurrender(UserObjectMixins, View):
    def get(self, request):
        try:
            userID = request.session["User_ID"]
            full_name = request.session["full_name"]
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")
            Customer_No_ = request.session["Customer_No_"]

            response = self.double_filtered_data(
                "/QyImprestSurrenders",
                "User_Id",
                "eq",
                userID,
                "and",
                "Account_No_",
                "eq",
                Customer_No_,
            )

            openSurrender = [x for x in response[1] if x["Status"] == "Open"]
            Pending = [x for x in response[1] if x["Status"] == "Pending Approval"]
            Approved = [x for x in response[1] if x["Status"] == "Released"]

            Released = self.double_filtered_data(
                "/QyImprests",
                "User_Id",
                "eq",
                userID,
                "and",
                "Status",
                "eq",
                "Released",
            )
            APPImp = [
                x
                for x in Released[1]
                if x["Surrendered"] == False
                and x["Posted"] == True
                and x["Account_No_"] == Customer_No_
            ]

        except requests.exceptions.RequestException as e:
            logging.exception(e)
            messages.info(request, "Whoops! Something went wrong. Please Retry")
            return redirect("dashboard")
        except KeyError as e:
            logging.exception(e)
            messages.info(request, "Session Expired. Please Login")
            return redirect("auth")

        ctx = {
            "today": self.todays_date,
            "res": openSurrender,
            "full": full_name,
            "response": Approved,
            "app": APPImp,
            "pending": Pending,
            "encoded_string": encoded_string,
            "image_format": image_format,
        }

        return render(request, "imprestSurr.html", ctx)

    def post(self, request):
        try:
            usersId = request.session["User_ID"]
            staffNo = request.session["Employee_No_"]
            accountNo = request.session["Customer_No_"]
            surrenderNo = request.POST.get("surrenderNo")
            imprestIssueDocNo = request.POST.get("imprestIssueDocNo")
            purpose = request.POST.get("purpose")
            myAction = request.POST.get("myAction")
            soap_headers = request.session["soap_headers"]

            if not imprestIssueDocNo:
                messages.error(request, "Select Imprest to Surrender")
                return redirect("imprestSurr")

            response = self.make_soap_request(
                soap_headers,
                "FnImprestSurrenderHeader",
                surrenderNo,
                imprestIssueDocNo,
                accountNo,
                purpose,
                usersId,
                staffNo,
                myAction,
            )
            if response != "0":
                messages.success(request, "Request Successful")
                return redirect("IMPSurrender", pk=response)
            messages.error(request, response)
            return redirect("imprestSurr")
        except Exception as e:
            messages.error(request, f"Failed, {e}")
            logging.exception(e)
            return redirect("imprestSurr")


class SurrenderDetails(UserObjectMixins, View):
    def get(self, request, pk):
        try:
            userID = request.session["User_ID"]
            full_name = request.session["full_name"]
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")
            res = {}

            response = self.double_filtered_data(
                "/QyImprestSurrenders", "No_", "eq", pk, "and", "User_Id", "eq", userID
            )
            for imprest in response[1]:
                res = imprest
            Imprest_RES = self.one_filter(
                "/QyReceiptsAndPaymentTypes", "Type", "eq", "Imprest"
            )
            res_type = [x for x in Imprest_RES[1]]

            res_approver = self.one_filter(
                "/QyApprovalEntries", "Document_No_", "eq", pk
            )
            Approvers = [x for x in res_approver[1]]

            res_file = self.one_filter("/QyDocumentAttachments", "No_", "eq", pk)
            allFiles = [x for x in res_file[1]]

            RejectedResponse = self.one_filter(
                "/QyApprovalCommentLines", "Document_No_", "eq", pk
            )
            Comments = [x for x in RejectedResponse[1]]

            responses = self.one_filter("/QyImprestSurrenderLines", "No", "eq", pk)
            openLines = [x for x in responses[1] if x["No"] == pk]

        except requests.exceptions.ConnectionError as e:
            logging.exception(e)
            return redirect("imprestSurr")
        except KeyError as e:
            logging.exception(e)
            messages.info(request, "Session Expired. Please Login")
            return redirect("auth")

        ctx = {
            "today": self.todays_date,
            "res": res,
            "line": openLines,
            "Approvers": Approvers,
            "type": res_type,
            "full": full_name,
            "file": allFiles,
            "Comments": Comments,
            "encoded_string": encoded_string,
            "image_format": image_format,
        }

        return render(request, "SurrenderDetail.html", ctx)

    def post(self, request, pk):
        try:
            lineNo = int(request.POST.get("lineNo"))
            actualSpent = float(request.POST.get("actualSpent"))
            soap_headers = request.session["soap_headers"]

            response = self.make_soap_request(
                soap_headers, "FnImprestSurrenderLine", lineNo, pk, actualSpent
            )
            if response == True:
                messages.success(request, "Request Successful")
                return redirect("IMPSurrender", pk=pk)
            messages.error(request, response)
            return redirect("IMPSurrender", pk=pk)
        except Exception as e:
            messages.error(request, f"Failed, {e}")
            logging.exception(e)
            return redirect("IMPSurrender", pk=pk)


class UploadSurrenderAttachment(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            attachments = request.FILES.getlist("attachment")
            soap_headers = request.session["soap_headers"]
            tableID = 52177430
            attachment_names = []
            response = False

            for file in attachments:
                fileName = file.name
                attachment_names.append(fileName)
                attachment = base64.b64encode(file.read())

                response = self.upload_attachment(
                    soap_headers,
                    pk,
                    fileName,
                    attachment,
                    tableID,
                    request.session["User_ID"],
                )
            if response is not None:
                if response == True:
                    messages.success(
                        request,
                        "Uploaded {} attachments successfully".format(len(attachments)),
                    )
                    return redirect("IMPSurrender", pk=pk)
                messages.error(request, "Upload failed: {}".format(response))
                return redirect("IMPSurrender", pk=pk)
            messages.error(request, "Upload failed: Response from server was None")
            return redirect("IMPSurrender", pk=pk)
        except Exception as e:
            messages.error(request, "Upload failed: {}".format(e))
            logging.exception(e)
            return redirect("IMPSurrender", pk=pk)


class DeleteSurrenderAttachment(UserObjectMixins, View):
    def post(self, request, pk):
        docID = int(request.POST.get("docID"))
        tableID = int(request.POST.get("tableID"))
        soap_headers = request.session["soap_headers"]
        try:
            response = self.make_soap_request(
                soap_headers, "FnDeleteDocumentAttachment", pk, docID, tableID
            )
            if response == True:
                messages.success(request, "Deleted Successfully")
                return redirect("IMPSurrender", pk=pk)
            messages.success(request, "Deleted Successfully")
            return redirect("IMPSurrender", pk=pk)
        except Exception as e:
            messages.error(request, f"Failed, {e}")
            logging.exception(e)
            return redirect("IMPSurrender", pk=pk)


class FnGenerateImprestSurrenderReport(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            nameChars = "".join(
                secrets.choice(string.ascii_uppercase + string.digits) for i in range(5)
            )
            filenameFromApp = pk + str(nameChars) + ".pdf"
            soap_headers = request.session["soap_headers"]
            response = self.make_soap_request(
                soap_headers, "FnGenerateImprestSurrenderReport", pk, filenameFromApp
            )
            buffer = BytesIO.BytesIO()
            content = base64.b64decode(response)
            buffer.write(content)
            responses = HttpResponse(
                buffer.getvalue(),
                content_type="application/pdf",
            )
            responses["Content-Disposition"] = f"inline;filename={filenameFromApp}"
            return responses
        except Exception as e:
            messages.error(request, f"Failed, {e}")
            logging.exception(e)
            return redirect("IMPSurrender", pk=pk)


class SurrenderApproval(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            requisitionNo = request.POST.get("requisitionNo")
            soap_headers = request.session["soap_headers"]

            response = self.make_soap_request(
                soap_headers,
                "FnRequestPaymentApproval",
                request.session["Employee_No_"],
                requisitionNo,
            )
            if response == True:
                messages.success(request, "Approval Request Sent Successfully")
                return redirect("IMPSurrender", pk=pk)
            messages.error(request, response)
            return redirect("IMPSurrender", pk=pk)
        except Exception as e:
            messages.error(request, f"Failed, {e}")
            logging.exception(e)
            return redirect("IMPSurrender", pk=pk)


class FnCancelSurrenderApproval(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            requisitionNo = request.POST.get("requisitionNo")
            soap_headers = request.session["soap_headers"]

            response = self.make_soap_request(
                soap_headers,
                "FnCancelPaymentApproval",
                request.session["Employee_No_"],
                requisitionNo,
            )
            if response == True:
                messages.success(request, "Cancel Approval Successful")
                return redirect("IMPSurrender", pk=pk)
            messages.success(request, response)
            return redirect("IMPSurrender", pk=pk)
        except Exception as e:
            messages.error(request, f"Failed, {e}")
            logging.exception(e)
            return redirect("IMPSurrender", pk=pk)


class StaffClaim(UserObjectMixins, View):
    def get(self, request):
        try:
            userID = request.session["User_ID"]
            full_name = request.session["full_name"]
            openClaim = []
            Pending = []
            Approved = []
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")

            response = self.one_filter("/QyStaffClaims", "User_Id", "eq", userID)
            openClaim = [x for x in response[1] if x["Status"] == "Open"]
            Pending = [x for x in response[1] if x["Status"] == "Pending Approval"]
            Approved = [x for x in response[1] if x["Status"] == "Released"]

            res_claim = self.comparison_double_filter(
                "/QyImprestSurrenders",
                "User_Id",
                "eq",
                userID,
                "and",
                "Actual_Amount_Spent",
                "gt",
                "Imprest_Amount",
            )
            My_Claim = [x for x in res_claim[1]]

        except requests.exceptions.ConnectionError as e:
            logging.exception(e)
            messages.info(request, e)
            return redirect("auth")
        except KeyError:
            messages.info(request, "Session Expired. Please Login")
            return redirect("auth")

        ctx = {
            "today": self.todays_date,
            "res": openClaim,
            "response": Approved,
            "my_claim": My_Claim,
            "pending": Pending,
            "full": full_name,
            "encoded_string": encoded_string,
            "image_format": image_format,
        }
        return render(request, "staffClaim.html", ctx)

    def post(self, request):
        try:
            soap_headers = request.session["soap_headers"]
            accountNo = request.session["Customer_No_"]
            usersId = request.session["User_ID"]
            staffNo = request.session["Employee_No_"]
            claimNo = request.POST.get("claimNo")
            claimType = int(request.POST.get("claimType"))
            imprestSurrDocNo = request.POST.get("imprestSurrDocNo")
            purpose = request.POST.get("purpose")
            myAction = request.POST.get("myAction")

            if not imprestSurrDocNo:
                imprestSurrDocNo = " "

            response = self.make_soap_request(
                soap_headers,
                "FnStaffClaimHeader",
                claimNo,
                claimType,
                accountNo,
                purpose,
                usersId,
                staffNo,
                imprestSurrDocNo,
                myAction,
            )
            if response != "0" and response != "" and response != None:
                messages.success(request, "success")
                return redirect("ClaimDetail", pk=response)
            messages.error(request, f"{response}")
            return redirect("claim")
        except Exception as e:
            messages.error(request, f"{e}")
            logging.exception(e)
            return redirect("claim")


class ClaimDetails(UserObjectMixins, View):
    def get(self, request, pk):
        try:
            userID = request.session["User_ID"]
            full_name = request.session["full_name"]
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")

            response = self.double_filtered_data(
                "/QyStaffClaims", "No_", "eq", pk, "and", "User_Id", "eq", userID
            )
            for claim in response[1]:
                res = claim

            Claim_RES = self.one_filter(
                "/QyReceiptsAndPaymentTypes", "Type", "eq", "Claim"
            )
            res_type = [x for x in Claim_RES[1]]

            res_approver = self.one_filter(
                "/QyApprovalEntries", "Document_No_", "eq", pk
            )
            Approvers = [x for x in res_approver[1]]

            res_file = self.one_filter("/QyDocumentAttachments", "No_", "eq", pk)
            allFiles = [x for x in res_file[1]]

            RejectedResponse = self.one_filter(
                "/QyApprovalCommentLines", "Document_No_", "eq", pk
            )
            Comments = [x for x in RejectedResponse[1]]

            res_Line = self.one_filter("/QyStaffClaimLines", "No", "eq", pk)
            openLines = [x for x in res_Line[1] if x["No"] == pk]

        except requests.exceptions.ConnectionError as e:
            logging.exception(e)
            return redirect("claim")
        except KeyError:
            messages.info(request, "Session Expired. Please Login")
            return redirect("auth")

        ctx = {
            "today": self.todays_date,
            "res": res,
            "res_type": res_type,
            "Approvers": Approvers,
            "line": openLines,
            "full": full_name,
            "file": allFiles,
            "Comments": Comments,
            "encoded_string": encoded_string,
            "image_format": image_format,
        }

        return render(request, "ClaimDetail.html", ctx)

    def post(self, request, pk):
        try:
            soap_headers = request.session["soap_headers"]
            claimNo = pk
            accountNo = request.session["Customer_No_"]
            lineNo = int(request.POST.get("lineNo"))
            claimType = request.POST.get("claimType")
            amount = float(request.POST.get("amount"))
            expenditureDate = datetime.strptime(
                request.POST.get("expenditureDate"), "%Y-%m-%d"
            ).date()
            expenditureDescription = request.POST.get("expenditureDescription")
            attach = request.FILES.getlist("attachment")
            myAction = request.POST.get("myAction")
            tableID = 52177431
            claimReceiptNo = ""
            dimension3 = ""
            if len(attach) == 0:
                messages.error(
                    request, "You have to attach a document to support your claim"
                )
                return redirect("ClaimDetail", pk=pk)

            response = self.make_soap_request(
                soap_headers,
                "FnStaffClaimLine",
                lineNo,
                claimNo,
                claimType,
                accountNo,
                amount,
                claimReceiptNo,
                dimension3,
                expenditureDate,
                expenditureDescription,
                myAction,
            )

            if response != "0":
                for files in attach:
                    fileName = request.FILES["attachment"].name
                    attachment = base64.b64encode(files.read())
                    try:
                        responses = self.make_soap_request(
                            soap_headers,
                            "FnUploadAttachedDocument",
                            pk + "#" + str(response),
                            fileName,
                            attachment,
                            tableID,
                            request.session["User_ID"],
                        )
                        if responses == True:
                            messages.success(request, "Request Successful")
                            return redirect("ClaimDetail", pk=pk)
                        messages.error(request, "Failed, Try Again")
                        return redirect("ClaimDetail", pk=pk)
                    except Exception as e:
                        messages.error(request, f"Failed, {e}")
                        logging.exception(e)
        except Exception as e:
            messages.error(request, f"Failed, {e}")
            logging.exception(e)
            return redirect("ClaimDetail", pk=pk)


class ClaimApproval(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            requisitionNo = request.POST.get("requisitionNo")
            soap_headers = request.session["soap_headers"]

            response = self.make_soap_request(
                soap_headers,
                "FnRequestPaymentApproval",
                request.session["Employee_No_"],
                requisitionNo,
            )
            if response == True:
                messages.success(request, "Approval Request Sent Successfully")
                return redirect("ClaimDetail", pk=pk)
            if response == False:
                messages.error(request, response)
                return redirect("ClaimDetail", pk=pk)
        except Exception as e:
            messages.error(request, f"Failed, {e}")
            logging.exception(e)
            return redirect("ClaimDetail", pk=pk)


class DeleteClaimAttachment(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            soap_headers = request.session["soap_headers"]
            docID = int(request.POST.get("docID"))
            tableID = int(request.POST.get("tableID"))
            response = self.delete_attachment(soap_headers, pk, docID, tableID)
            if response == True:
                messages.success(request, "Deleted Successfully")
                return redirect("ClaimDetail", pk=pk)
            if response == False:
                messages.error(request, response)
                return redirect("ClaimDetail", pk=pk)
        except Exception as e:
            messages.error(request, f"Failed, {e}")
            logging.exception(e)
            return redirect("ClaimDetail", pk=pk)


class FnCancelClaimApproval(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            requisitionNo = request.POST.get("requisitionNo")
            soap_headers = request.session["soap_headers"]
            response = self.make_soap_request(
                soap_headers,
                "FnCancelPaymentApproval",
                request.session["Employee_No_"],
                requisitionNo,
            )
            print("response", response)
            if response == True:
                messages.success(request, "Cancel Approval Successful")
                return redirect("ClaimDetail", pk=pk)
            if response == False:
                messages.error(request, response)
                return redirect("ClaimDetail", pk=pk)
        except Exception as e:
            messages.error(request, f"Failed, {e}")
            logging.exception(e)
            return redirect("ClaimDetail", pk=pk)


class FnDeleteStaffClaimLine(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            lineNo = int(request.POST.get("lineNo"))
            soap_headers = request.session["soap_headers"]
            response = self.make_soap_request(
                soap_headers, "FnDeleteStaffClaimLine", lineNo, pk
            )
            if response == True:
                messages.success(request, "Successfully Deleted")
                return redirect("ClaimDetail", pk=pk)
            if response == False:
                messages.error(request, f"Failed, {e}")
                return redirect("ClaimDetail", pk=pk)
        except Exception as e:
            messages.error(request, f"Failed, {e}")
            logging.exception(e)
            return redirect("ClaimDetail", pk=pk)


class FnGenerateStaffClaimReport(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            soap_headers = request.session["soap_headers"]
            filenameFromApp = f"Claim{pk}.pdf"
            response = self.make_soap_request(
                soap_headers,
                "FnGenerateStaffClaimReport",
                request.session["Employee_No_"],
                filenameFromApp,
                pk,
            )
            content = base64.b64decode(response)
            response = HttpResponse(content, content_type="application/pdf")
            response["Content-Disposition"] = f"attachment;filename={filenameFromApp}"
            return response
        except Exception as e:
            messages.error(request, f"Failed, {e}")
            logging.exception(e)
            return redirect("ClaimDetail", pk=pk)


class PettyCash(UserObjectMixins, View):
    async def get(self, request):
        try:
            full_Name = await sync_to_async(request.session.__getitem__)("full_name")
            User_ID = await sync_to_async(request.session.__getitem__)("User_ID")
            ctx = {}
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")
            not_surrendered_count = 0
            async with aiohttp.ClientSession() as session:
                task_get_advances = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyPettyCashHeaders", "Created_By", "eq", User_ID
                    )
                )
                response = await asyncio.gather(task_get_advances)
                new_cash_headers = [x for x in response[0] if x["Status"] == "Open"]
                pending_cash_header = [
                    x for x in response[0] if x["Status"] == "Pending Approval"
                ]
                released_cash_header = [
                    x for x in response[0] if x["Status"] == "Released"
                ]
                not_surrendered_count = len(
                    [
                        x
                        for x in response[0]
                        if x["Status"] == "Released" and x["Surrendered"] == False
                    ]
                )

                ctx = {
                    "cash_headers": new_cash_headers,
                    "full": full_Name,
                    "pending_cash_header": pending_cash_header,
                    "released_cash_header": released_cash_header,
                    "encoded_string": encoded_string,
                    "image_format": image_format,
                    "not_surrendered_count": not_surrendered_count,
                }
        except Exception as e:
            logging.exception(e)
            return redirect("dashboard")

        return render(request, "pettyCash.html", ctx)

    async def post(self, request):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)(
                "soap_headers"
            )
            docNo = request.POST.get("docNo")
            Payee = request.POST.get("Payee")
            PaymentNarration = request.POST.get("PaymentNarration")
            User_ID = await sync_to_async(request.session.__getitem__)("User_ID")
            myAction = request.POST.get("myAction")
            response = self.make_soap_request(
                soap_headers,
                "FnPettyCashHeader",
                docNo,
                Payee,
                PaymentNarration,
                User_ID,
                myAction,
            )

            print(response)
            if response != "" and response != None and response != "0":
                messages.success(request, "Saved successfully")
                return redirect("pettyCashDetails", pk=response)
            messages.error(request, f"{response}")
            return redirect("pettyCash")

        except Exception as e:
            logging.exception(e)
            messages.error(request, f"{e}")
            return redirect("pettyCash")


class PettyCashDetails(UserObjectMixins, View):
    def get(self, request, pk):
        try:
            userID = request.session["User_ID"]
            res = {}
            full_name = request.session["full_name"]
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")
            CashMgtSetup = 0

            response = self.double_filtered_data(
                "/QyPettyCashHeaders",
                "No_",
                "eq",
                pk,
                "and",
                "Created_By",
                "eq",
                userID,
            )
            for imprest in response[1]:
                res = imprest

            ReceiptsAndPaymentTypes = config.O_DATA.format("/QyReceiptsAndPaymentTypes")
            ReceiptsAndPaymentTypesResponse = self.get_object(ReceiptsAndPaymentTypes)

            res_type = [
                x
                for x in ReceiptsAndPaymentTypesResponse["value"]
                if x["Float_Imprest"] == True
            ]

            res_approver = self.one_filter(
                "/QyApprovalEntries", "Document_No_", "eq", pk
            )
            Approvers = [x for x in res_approver[1]]

            responses = self.one_filter("/QyPettyCashLines", "No", "eq", pk)
            openLines = [x for x in responses[1] if x["No"] == pk]

            res_file = self.one_filter("/QyDocumentAttachments", "No_", "eq", pk)
            allFiles = [x for x in res_file[1]]

            RejectedResponse = self.one_filter(
                "/QyApprovalCommentLines", "Document_No_", "eq", pk
            )
            Comments = [x for x in RejectedResponse[1]]

            QyCashMgtSetup = config.O_DATA.format("/QyCashMgtSetup")
            CashMgtSetupResponse = self.get_object(QyCashMgtSetup)

            for cash in CashMgtSetupResponse["value"]:
                CashMgtSetup = cash["Petty_Cash_Max"]

        except Exception as e:
            logging.exception(e)
            messages.error(request, f"Failed, {e}")
            return redirect("pettyCash")
        ctx = {
            "res": res,
            "line": openLines,
            "Approvers": Approvers,
            "type": res_type,
            "full": full_name,
            "file": allFiles,
            "Comments": Comments,
            "encoded_string": encoded_string,
            "image_format": image_format,
            "CashMgtSetup": CashMgtSetup,
        }
        return render(request, "pettyCashDetails.html", ctx)

    def post(self, request, pk):
        try:
            soap_headers = request.session["soap_headers"]
            docNo = request.POST.get("docNo")
            lineNo = int(request.POST.get("lineNo"))
            PettyCashType = request.POST.get("requisitionType")
            paymentNarration = request.POST.get("paymentNarration")
            amount = request.POST.get("amount")
            myUserID = request.session["User_ID"]
            myAction = request.POST.get("myAction")

            if not amount:
                amount = 0
            response = self.make_soap_request(
                soap_headers,
                "FnPettyCashLine",
                docNo,
                lineNo,
                PettyCashType,
                paymentNarration,
                float(amount),
                myUserID,
                myAction,
            )
            if response == True:
                messages.success(request, "Saved successfully")
                return redirect("pettyCashDetails", pk)
            messages.error(request, f"{response}")
            return redirect("pettyCashDetails", pk)

        except Exception as e:
            logging.exception(e)
            messages.error(request, f"{e}")
            return redirect("pettyCashDetails", pk)


class PettyCashAttachment(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            attachments = request.FILES.getlist("attachment")
            soap_headers = request.session["soap_headers"]
            tableID = 52177430
            attachment_names = []
            response = False

            for file in attachments:
                fileName = file.name
                attachment_names.append(fileName)
                attachment = base64.b64encode(file.read())

                response = self.upload_attachment(
                    soap_headers,
                    pk,
                    fileName,
                    attachment,
                    tableID,
                    request.session["User_ID"],
                )
            if response is not None:
                if response == True:
                    messages.success(
                        request,
                        "Uploaded {} attachments successfully".format(len(attachments)),
                    )
                    return redirect("pettyCashDetails", pk=pk)
                messages.error(request, "Upload failed: {}".format(response))
                return redirect("pettyCashDetails", pk=pk)
            messages.error(request, "Upload failed: Response from server was None")
            return redirect("pettyCashDetails", pk=pk)
        except Exception as e:
            messages.error(request, "Upload failed: {}".format(e))
            logging.exception(e)
            return redirect("pettyCashDetails", pk=pk)


class FnRequestPettyCashApproval(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            soap_headers = request.session["soap_headers"]
            response = self.make_soap_request(
                soap_headers,
                "FnRequestPaymentApproval",
                request.session["Employee_No_"],
                pk,
            )
            if response == True:
                messages.success(request, "Approval Request Sent Successfully")
                return redirect("pettyCashDetails", pk)
            messages.success(request, response)
            return redirect("pettyCashDetails", pk)
        except Exception as e:
            messages.error(request, f"Failed, {e}")
            logging.exception(e)
            return redirect("pettyCashDetails", pk)


class FnCancelPettyApproval(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            soap_headers = request.session["soap_headers"]
            response = self.make_soap_request(
                soap_headers,
                "FnCancelPaymentApproval",
                request.session["Employee_No_"],
                pk,
            )
            if response == True:
                messages.success(request, "Cancel Approval Successful")
                return redirect("pettyCashDetails", pk)
            messages.success(request, response)
            return redirect("pettyCashDetails", pk)
        except Exception as e:
            messages.error(request, f"Failed, {e}")
            logging.exception(e)
            return redirect("pettyCashDetails", pk)


class PettyCashSurrender(UserObjectMixins, View):
    def get(self, request):
        try:
            userID = request.session["User_ID"]
            full_name = request.session["full_name"]
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")
            Customer_No_ = request.session["Customer_No_"]

            ctx = {}

            response = self.one_filter(
                "/QyPettyCashSurrenderHeaders", "Created_By", "eq", userID
            )
            openSurrender = [x for x in response[1] if x["Status"] == "Open"]
            Pending = [x for x in response[1] if x["Status"] == "Pending Approval"]
            Approved = [x for x in response[1] if x["Status"] == "Released"]

            Released = self.double_filtered_data(
                "/QyPettyCashHeaders",
                "Created_By",
                "eq",
                userID,
                "and",
                "Status",
                "eq",
                "Released",
            )
            APPImp = [
                x
                for x in Released[1]
                if x["Surrendered"] == False
                and x["Posted"] == True
                and x["Account_No_"] == Customer_No_
            ]

        except requests.exceptions.RequestException as e:
            logging.exception(e)
            messages.info(request, "Whoops! Something went wrong. Please Retry")
            return redirect("dashboard")
        except KeyError as e:
            logging.exception(e)
            messages.info(request, "Session Expired. Please Login")
            return redirect("auth")

        ctx = {
            "res": openSurrender,
            "full": full_name,
            "response": Approved,
            "app": APPImp,
            "pending": Pending,
            "encoded_string": encoded_string,
            "image_format": image_format,
        }

        return render(request, "pettySurrender.html", ctx)

    def post(self, request):
        try:
            soap_headers = request.session["soap_headers"]
            usersId = request.session["User_ID"]
            surrenderNo = request.POST.get("surrenderNo")
            imprestIssueDocNo = request.POST.get("imprestIssueDocNo")
            myAction = request.POST.get("myAction")

            if not imprestIssueDocNo:
                messages.error(request, "Select petty Cash to Surrender")
                return redirect("PettyCashSurrender")

            response = self.make_soap_request(
                soap_headers,
                "FnPettyCashSurrenderHeader",
                surrenderNo,
                imprestIssueDocNo,
                usersId,
                myAction,
            )
            if response != "0":
                messages.success(request, "Request Successful")
                return redirect("PettySurrenderDetails", pk=response)
            messages.error(request, response)
            return redirect("PettyCashSurrender")
        except Exception as e:
            messages.error(request, f"Failed, {e}")
            logging.exception(e)
            return redirect("PettyCashSurrender")


class PettySurrenderDetails(UserObjectMixins, View):
    def get(self, request, pk):
        try:
            userID = request.session["User_ID"]
            full_name = request.session["full_name"]
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")
            res = {}

            response = self.double_filtered_data(
                "/QyPettyCashSurrenderHeaders",
                "No_",
                "eq",
                pk,
                "and",
                "Created_By",
                "eq",
                userID,
            )
            for imprest in response[1]:
                res = imprest
            res_approver = self.one_filter(
                "/QyApprovalEntries", "Document_No_", "eq", pk
            )
            Approvers = [x for x in res_approver[1]]

            res_file = self.one_filter("/QyDocumentAttachments", "No_", "eq", pk)
            allFiles = [x for x in res_file[1]]

            RejectedResponse = self.one_filter(
                "/QyApprovalCommentLines", "Document_No_", "eq", pk
            )
            Comments = [x for x in RejectedResponse[1]]

            responses = self.one_filter("/QyPettyCashSurrenderLines", "No", "eq", pk)
            openLines = [x for x in responses[1] if x["No"] == pk]

        except requests.exceptions.ConnectionError as e:
            logging.exception(e)
            return redirect("PettyCashSurrender")
        except KeyError as e:
            logging.exception(e)
            messages.info(request, "Session Expired. Please Login")
            return redirect("auth")

        ctx = {
            "res": res,
            "line": openLines,
            "Approvers": Approvers,
            "full": full_name,
            "file": allFiles,
            "Comments": Comments,
            "encoded_string": encoded_string,
            "image_format": image_format,
        }

        return render(request, "pettyCashSurrenderDetails.html", ctx)

    def post(self, request, pk):
        try:
            lineNo = int(request.POST.get("lineNo"))
            actualSpent = float(request.POST.get("actualSpent"))
            soap_headers = request.session["soap_headers"]
            narration = request.POST.get("narration")
            userID = request.session["User_ID"]

            response = self.make_soap_request(
                soap_headers,
                "FnPettyCashSurrenderLine",
                pk,
                lineNo,
                narration,
                actualSpent,
                userID,
            )
            if response == True:
                messages.success(request, "Request Successful")
                return redirect("PettySurrenderDetails", pk=pk)
            messages.error(request, response)
            return redirect("PettySurrenderDetails", pk=pk)
        except Exception as e:
            messages.error(request, f"Failed, {e}")
            logging.exception(e)
            return redirect("PettySurrenderDetails", pk=pk)


class DeletePettySurrenderAttachment(UserObjectMixins, View):
    def post(self, request, pk):
        docID = int(request.POST.get("docID"))
        tableID = int(request.POST.get("tableID"))
        soap_headers = request.session["soap_headers"]
        try:
            response = self.make_soap_request(
                soap_headers, "FnDeleteDocumentAttachment", pk, docID, tableID
            )
            if response == True:
                messages.success(request, "Deleted Successfully")
                return redirect("PettySurrenderDetails", pk=pk)
            messages.success(request, "Deleted Successfully")
            return redirect("PettySurrenderDetails", pk=pk)
        except Exception as e:
            messages.error(request, f"Failed, {e}")
            logging.exception(e)
            return redirect("PettySurrenderDetails", pk=pk)


class UploadPettySurrenderAttachment(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            attachments = request.FILES.getlist("attachment")
            soap_headers = request.session["soap_headers"]
            tableID = 52177430
            attachment_names = []
            response = False

            for file in attachments:
                fileName = file.name
                attachment_names.append(fileName)
                attachment = base64.b64encode(file.read())

                response = self.upload_attachment(
                    soap_headers,
                    pk,
                    fileName,
                    attachment,
                    tableID,
                    request.session["User_ID"],
                )
            if response is not None:
                if response == True:
                    messages.success(
                        request,
                        "Uploaded {} attachments successfully".format(len(attachments)),
                    )
                    return redirect("PettySurrenderDetails", pk=pk)
                messages.error(request, "Upload failed: {}".format(response))
                return redirect("PettySurrenderDetails", pk=pk)
            messages.error(request, "Upload failed: Response from server was None")
            return redirect("PettySurrenderDetails", pk=pk)
        except Exception as e:
            messages.error(request, "Upload failed: {}".format(e))
            logging.exception(e)
            return redirect("PettySurrenderDetails", pk=pk)


class PettySurrenderApproval(UserObjectMixins, View):
    async def post(self, request, pk):
        try:
            requisitionNo = request.POST.get("requisitionNo")
            soap_headers = await sync_to_async(request.session.__getitem__)(
                "soap_headers"
            )

            async with aiohttp.ClientSession() as session:
                task = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyDocumentAttachments", "No_", "eq", pk
                    )
                )
                responses = await asyncio.gather(task)

                if len([x for x in responses[0]]) > 0:
                    response = self.make_soap_request(
                        soap_headers,
                        "FnRequestPaymentApproval",
                        request.session["Employee_No_"],
                        requisitionNo,
                    )
                    if response == True:
                        messages.success(request, "Approval Request Sent Successfully")
                        return redirect("PettySurrenderDetails", pk=pk)
                    messages.error(request, f"{response}")
                    return redirect("PettySurrenderDetails", pk=pk)
                else:
                    messages.error(
                        request,
                        "You have to attach a document before submitting for approval",
                    )
                    return redirect("PettySurrenderDetails", pk=pk)
        except Exception as e:
            messages.error(request, f"Failed, {e}")
            logging.exception(e)
            return redirect("PettySurrenderDetails", pk=pk)


class FnCancelPettySurrenderApproval(UserObjectMixins, View):
    def post(self, request, pk):
        try:
            requisitionNo = request.POST.get("requisitionNo")
            soap_headers = request.session["soap_headers"]

            response = self.make_soap_request(
                soap_headers,
                "FnCancelPaymentApproval",
                request.session["Employee_No_"],
                requisitionNo,
            )
            if response == True:
                messages.success(request, "Cancel Approval Successful")
                return redirect("PettySurrenderDetails", pk=pk)
            messages.success(request, response)
            return redirect("PettySurrenderDetails", pk=pk)
        except Exception as e:
            messages.error(request, f"Failed, {e}")
            logging.exception(e)
            return redirect("PettySurrenderDetails", pk=pk)
