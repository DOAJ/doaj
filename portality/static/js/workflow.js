window.doaj = window.doaj || {};
doaj.workflow = doaj.workflow || {};

///////////////// notes //////////////////////

doaj.workflow.notes = doaj.workflow.notes || {};

doaj.workflow.notes.config = {
    formSelector: "",
    resourceId: "",
    resourceType: "application",
    noteBaseUrl: "",
    cloneCount: 0,
    initialised: false
};

doaj.workflow.notes.REMOVE_SVG =
    `<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor"
         stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="feather feather-x"
         aria-hidden="true">
        <line x1="18" y1="6" x2="6" y2="18"></line>
        <line x1="6" y1="6" x2="18" y2="18"></line>
    </svg>`;

doaj.workflow.notes.getForm = function () {
    return jQuery(doaj.workflow.notes.config.formSelector);
};

doaj.workflow.notes.noteUrl = function (noteId) {
    return doaj.workflow.notes.config.noteBaseUrl + "/" + encodeURIComponent(noteId);
};

doaj.workflow.notes.getNotesList = function () {
    return doaj.workflow.notes.getForm().find("ul").first();
};

doaj.workflow.notes.getTemplateFieldset = function () {
    return doaj.workflow.notes.getForm().find("#note_template").first();
};

doaj.workflow.notes.getErrorContainer = function ($scope) {
    var $container = $scope.find(".error-container").first();
    if ($container.length === 0) {
        $container = jQuery("<div class=\"error-container\"></div>");
        $scope.prepend($container);
    }
    return $container;
};

doaj.workflow.notes.clearErrors = function ($scope) {
    doaj.workflow.notes.getErrorContainer($scope).empty();
};

doaj.workflow.notes.escapeHtml = function (value) {
    return jQuery("<div></div>").text(value || "").html();
};

doaj.workflow.notes.showError = function ($scope, message) {
    doaj.workflow.notes.getErrorContainer($scope).html(
        '<div class="error" style="color: red; font-weight: bold;">' + doaj.workflow.notes.escapeHtml(message) + '</div>'
    );
};

doaj.workflow.notes.extractErrorMessage = function (jqXHR, fallback) {
    if (jqXHR.responseJSON) {
        if (jqXHR.responseJSON.error) {
            return jqXHR.responseJSON.error;
        }
        if (jqXHR.responseJSON.message) {
            return jqXHR.responseJSON.message;
        }
    }

    if (jqXHR.responseText) {
        return jqXHR.responseText;
    }

    return fallback;
};

doaj.workflow.notes.getNoteTextField = function ($scope) {
    return $scope.find('textarea[name$="note_text"], textarea[id$="note_text"], textarea').first();
};

doaj.workflow.notes.getNoteIdField = function ($scope) {
    return $scope.find('input[type="hidden"][name$="note_id"], input[type="hidden"][id$="note_id"]').first();
};

doaj.workflow.notes.getFieldBySuffix = function ($scope, suffix) {
    return $scope.find('[name$="' + suffix + '"], [id$="' + suffix + '"]').first();
};

doaj.workflow.notes.setBusy = function ($scope, busy) {
    $scope.find("button").prop("disabled", busy);
};

doaj.workflow.notes.ensureNoteIdField = function ($fieldset) {
    var $noteId = doaj.workflow.notes.getNoteIdField($fieldset);
    if ($noteId.length === 0) {
        $noteId = jQuery('<input type="hidden" name="note_id">');
        $fieldset.prepend($noteId);
    }
    return $noteId;
};

doaj.workflow.notes.rebaseCloneIds = function ($fieldset, suffix) {
    var idMap = {};

    $fieldset.add($fieldset.find("[id]")).each(function () {
        var currentId = this.id;
        if (!currentId) {
            return;
        }
        idMap[currentId] = currentId + "_" + suffix;
        this.id = idMap[currentId];
    });

    $fieldset.find("label[for]").each(function () {
        var labelFor = jQuery(this).attr("for");
        if (idMap[labelFor]) {
            jQuery(this).attr("for", idMap[labelFor]);
        }
    });
};

doaj.workflow.notes.normaliseNote = function (response, fallbackText) {
    return {
        id: response.id || response.note_id || "",
        text: response.note || response.note_text || fallbackText || "",
        created: response.date || response.created_date || "",
        lastUpdated: response.last_updated || response.note_last_updated || response.date || response.created_date || "",
        author: response.author_id || response.note_author || ""
    };
};

doaj.workflow.notes.createMetadataField = function (name, label) {
    var $wrapper = jQuery('<div class="js-note-metadata-field"></div>');
    jQuery('<label></label>').attr("for", name).text(label).appendTo($wrapper);
    jQuery('<input type="text" readonly="readonly">').attr({
        id: name,
        name: name,
        "data-note-meta": name
    }).appendTo($wrapper);
    return $wrapper;
};

doaj.workflow.notes.ensureMetadataFields = function ($fieldset) {
    var $container = $fieldset.find(".js-note-metadata").first();
    if ($container.length === 0) {
        $container = jQuery('<div class="js-note-metadata"></div>');
        $container.append(doaj.workflow.notes.createMetadataField("note_created", "Created"));
        $container.append(doaj.workflow.notes.createMetadataField("note_last_updated", "Last Updated"));
        $container.append(doaj.workflow.notes.createMetadataField("note_author", "Author"));

        var $firstButton = $fieldset.find("button").first();
        if ($firstButton.length > 0) {
            $container.insertBefore($firstButton);
        } else {
            $fieldset.append($container);
        }
    }
    return $container;
};

doaj.workflow.notes.setFieldValue = function ($fieldset, suffix, value) {
    var $field = doaj.workflow.notes.getFieldBySuffix($fieldset, suffix);
    if ($field.length === 0) {
        doaj.workflow.notes.ensureMetadataFields($fieldset);
        $field = doaj.workflow.notes.getFieldBySuffix($fieldset, suffix);
    }
    if ($field.length > 0) {
        $field.val(value || "");
    }
};

doaj.workflow.notes.ensureButtonsContainer = function ($fieldset) {
    var $container = $fieldset.find(".note-buttons-container").first();
    if ($container.length === 0) {
        $container = jQuery('<div class="note-buttons-container"></div>');
        $fieldset.append($container);
    }

    $fieldset.find("button").not($container.find("button")).appendTo($container);
    return $container;
};

doaj.workflow.notes.metadataSuffixByKey = {
    created: "note_created",
    last_updated: "note_last_updated",
    author: "note_author"
};

doaj.workflow.notes.placeDisplayElement = function ($fieldset, $element, prepend) {
    if (prepend) {
        $fieldset.prepend($element);
    } else {
        var $buttonsContainer = $fieldset.find(".note-buttons-container").first();
        if ($buttonsContainer.length > 0) {
            $element.insertBefore($buttonsContainer);
        } else {
            $fieldset.append($element);
        }
    }
};

doaj.workflow.notes.setDisplayValue = function ($fieldset, key, title, value, options) {
    var opts = options || {};
    var suffix = doaj.workflow.notes.metadataSuffixByKey[key] || key;

    if (opts.asInput) {
        var $inputField = doaj.workflow.notes.getFieldBySuffix($fieldset, suffix).first();

        if ($inputField.length > 0) {
            $inputField.val(value || "").prop("disabled", true);
            return;
        }

        var rowClass = "js-note-display-" + key;
        var $rows = $fieldset.find("." + rowClass);
        if ($rows.length > 1) {
            $rows.slice(1).remove();
        }

        var $row = $rows.first();
        if ($row.length === 0) {
            $row = jQuery('<div class="' + rowClass + '"></div>');
            var inputId = suffix + "_" + new Date().getTime() + "_" + Math.floor(Math.random() * 1000);
            jQuery('<label class="sr-only"></label>').attr("for", inputId).text(title).appendTo($row);
            jQuery('<input type="text" disabled="disabled">').attr({id: inputId, name: suffix}).appendTo($row);
        }

        doaj.workflow.notes.placeDisplayElement($fieldset, $row, !!opts.prepend);
        $row.find("label").first().text(title);
        $row.find("input").first().val(value || "").prop("disabled", true);
    } else {
        var displayClass = "js-note-display-" + key;
        var $rowsDisplay = $fieldset.find("." + displayClass);
        if ($rowsDisplay.length > 1) {
            $rowsDisplay.slice(1).remove();
        }

        var $displayRow = $rowsDisplay.first();
        if ($displayRow.length === 0) {
            $displayRow = jQuery('<div class="' + displayClass + '"><strong></strong><span></span></div>');
        }

        doaj.workflow.notes.placeDisplayElement($fieldset, $displayRow, !!opts.prepend);
        $displayRow.find("strong").first().text(title);
        $displayRow.find("span").first().text(" " + (value || ""));
    }
};

doaj.workflow.notes.addButton = function ($fieldset, action, text) {
    var $buttonsContainer = doaj.workflow.notes.ensureButtonsContainer($fieldset);
    var selector = '[data-note-action="' + action + '"]';
    var $existing = $buttonsContainer.find(selector);

    if ($existing.length > 1) {
        $existing.slice(1).remove();
    }

    var $button = $existing.first();
    if ($button.length === 0) {
        $button = jQuery('<button type="button" class="btn btn-primary"></button>').attr("data-note-action", action);
        $buttonsContainer.append($button);
    }

    $button.html(text);
};

doaj.workflow.notes.applyNoteToFieldset = function ($fieldset, note) {
    doaj.workflow.notes.ensureButtonsContainer($fieldset);
    doaj.workflow.notes.ensureNoteIdField($fieldset).val(note.id);
    doaj.workflow.notes.getNoteTextField($fieldset).val(note.text);
    doaj.workflow.notes.setDisplayValue($fieldset, "author", "Author", note.author, {prepend: true, asInput: true});
    doaj.workflow.notes.setDisplayValue($fieldset, "created", "Created", note.created, {prepend: true, asInput: true});
    doaj.workflow.notes.addButton($fieldset, "update", "Update");
    doaj.workflow.notes.addButton($fieldset, "remove", doaj.workflow.notes.REMOVE_SVG + " Remove");
    $fieldset.find('[data-note-action="update"], [data-note-action="remove"]').attr("type", "button");

    $fieldset.attr("data-note-role", "existing");
    $fieldset.find('[data-note-action="cancel"]').remove();
    $fieldset.find('[data-note-action="save"]').remove();
};

doaj.workflow.notes.validateNoteText = function (noteText) {
    return jQuery.trim(noteText || "") !== "";
};

doaj.workflow.notes.handleAdd = function (event) {
    event.preventDefault();

    var $template = doaj.workflow.notes.getTemplateFieldset();
    if ($template.length === 0) {
        return;
    }

    var $clone = $template.clone(false, false);
    var suffix = "draft_" + new Date().getTime() + "_" + doaj.workflow.notes.config.cloneCount;
    doaj.workflow.notes.config.cloneCount += 1;

    doaj.workflow.notes.rebaseCloneIds($clone, suffix);
    $clone.removeAttr("style");
    $clone.attr("data-note-role", "draft");
    doaj.workflow.notes.clearErrors($clone);
    doaj.workflow.notes.getNoteTextField($clone).val("");

    var $wrapper = jQuery("<li></li>").append($clone);
    var $notesList = doaj.workflow.notes.getNotesList();
    if ($notesList.length > 0) {
        $notesList.prepend($wrapper);
    } else {
        doaj.workflow.notes.getForm().find(".page-content").append($wrapper);
    }

    doaj.workflow.notes.getNoteTextField($clone).focus();
};

doaj.workflow.notes.handleSave = function (event) {
    event.preventDefault();

    var $fieldset = jQuery(this).closest("fieldset");
    var noteText = doaj.workflow.notes.getNoteTextField($fieldset).val();

    doaj.workflow.notes.clearErrors($fieldset);
    if (!doaj.workflow.notes.validateNoteText(noteText)) {
        doaj.workflow.notes.showError($fieldset, "Please enter a note before saving.");
        return;
    }

    doaj.workflow.notes.setBusy($fieldset, true);

    jQuery.ajax({
        url: doaj.workflow.notes.config.noteBaseUrl,
        method: "POST",
        dataType: "json",
        data: {
            resource_type: doaj.workflow.notes.config.resourceType,
            resource_id: doaj.workflow.notes.config.resourceId,
            note_text: noteText
        }
    }).done(function (response) {
        doaj.workflow.notes.clearErrors($fieldset);
        doaj.workflow.notes.applyNoteToFieldset($fieldset, doaj.workflow.notes.normaliseNote(response, noteText));
    }).fail(function (jqXHR) {
        doaj.workflow.notes.showError($fieldset, doaj.workflow.notes.extractErrorMessage(jqXHR, "Unable to save note."));
    }).always(function () {
        doaj.workflow.notes.setBusy($fieldset, false);
    });
};

doaj.workflow.notes.handleUpdate = function (event) {
    event.preventDefault();

    var $fieldset = jQuery(this).closest("fieldset");
    var $noteIdField = doaj.workflow.notes.getNoteIdField($fieldset);
    var noteId = $noteIdField.val();
    var noteText = doaj.workflow.notes.getNoteTextField($fieldset).val();

    doaj.workflow.notes.clearErrors($fieldset);
    if (!noteId) {
        doaj.workflow.notes.showError($fieldset, "Unable to update note because the note id is missing.");
        return;
    }
    if (!doaj.workflow.notes.validateNoteText(noteText)) {
        doaj.workflow.notes.showError($fieldset, "Please enter a note before updating.");
        return;
    }

    doaj.workflow.notes.setBusy($fieldset, true);

    jQuery.ajax({
        url: doaj.workflow.notes.noteUrl(noteId),
        method: "POST",
        dataType: "json",
        data: {
            resource_type: doaj.workflow.notes.config.resourceType,
            resource_id: doaj.workflow.notes.config.resourceId,
            note_text: noteText
        }
    }).done(function (response) {
        doaj.workflow.notes.clearErrors($fieldset);
        doaj.workflow.notes.applyNoteToFieldset($fieldset, doaj.workflow.notes.normaliseNote(response, noteText));
    }).fail(function (jqXHR) {
        doaj.workflow.notes.showError($fieldset, doaj.workflow.notes.extractErrorMessage(jqXHR, "Unable to update note."));
    }).always(function () {
        doaj.workflow.notes.setBusy($fieldset, false);
    });
};

doaj.workflow.notes.handleRemove = function (event) {
    event.preventDefault();

    var $fieldset = jQuery(this).closest("fieldset");
    var $noteIdField = doaj.workflow.notes.getNoteIdField($fieldset);
    var noteId = $noteIdField.val();

    doaj.workflow.notes.clearErrors($fieldset);
    if (!noteId) {
        doaj.workflow.notes.showError($fieldset, "Unable to remove note because the note id is missing.");
        return;
    }

    doaj.workflow.notes.setBusy($fieldset, true);

    jQuery.ajax({
        url: doaj.workflow.notes.noteUrl(noteId) + "?" + jQuery.param({
            resource_type: doaj.workflow.notes.config.resourceType,
            resource_id: doaj.workflow.notes.config.resourceId
        }),
        method: "DELETE",
        dataType: "json"
    }).done(function () {
        var $listItem = $fieldset.closest("li");
        if ($listItem.length > 0) {
            $listItem.remove();
        } else {
            $fieldset.remove();
        }
    }).fail(function (jqXHR) {
        doaj.workflow.notes.showError($fieldset, doaj.workflow.notes.extractErrorMessage(jqXHR, "Unable to remove note."));
    }).always(function () {
        doaj.workflow.notes.setBusy($fieldset, false);
    });
};

doaj.workflow.notes.handleCancel = function (event) {
    event.preventDefault();

    var $fieldset = jQuery(this).closest("fieldset");
    var $listItem = $fieldset.closest("li");
    if ($listItem.length > 0) {
        $listItem.remove();
    } else {
        $fieldset.remove();
    }
};

doaj.workflow.notes.init = function (config) {
    doaj.workflow.notes.config = jQuery.extend({}, doaj.workflow.notes.config, config || {});
    var $form = doaj.workflow.notes.getForm();
    var eventNamespace = ".doajWorkflowNotes";

    if ($form.length === 0) {
        return;
    }

    $form.off(eventNamespace);

    $form.on("submit" + eventNamespace, function (event) {
        event.preventDefault();
    });

    $form.on("click" + eventNamespace, '[data-note-action="add"]', doaj.workflow.notes.handleAdd);
    $form.on("click" + eventNamespace, '[data-note-action="save"]', doaj.workflow.notes.handleSave);
    $form.on("click" + eventNamespace, '[data-note-action="update"]', doaj.workflow.notes.handleUpdate);
    $form.on("click" + eventNamespace, '[data-note-action="remove"]', doaj.workflow.notes.handleRemove);
    $form.on("click" + eventNamespace, '[data-note-action="cancel"]', doaj.workflow.notes.handleCancel);

    doaj.workflow.notes.config.initialised = true;
};

///////////// locks //////////////

doaj.workflow.lock = doaj.workflow.lock || {};

doaj.workflow.lock.unlock = function(application_id) {
    let success_callback = (data) => {
        window.location.href = "/workflow/search";
    };

    let error_callback = (jqXHR, textStatus, errorThrown) => {
        alert("error releasing lock: " + textStatus + " " + errorThrown)
    };

    $.ajax({
        type: "POST",
        url: "/service/unlock/application/" + application_id,
        contentType: "application/json",
        dataType: "json",
        success : success_callback,
        error: error_callback
    })
};

doaj.workflow.lock.init = function() {
    $("#unlock").on("click", function() {
        let application_id = $(this).data("id");
        doaj.workflow.lock.unlock(application_id);
    });
}